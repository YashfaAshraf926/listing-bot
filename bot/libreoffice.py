"""Run LibreOffice headless for conversions (recalculate xlsx, export PDF).

A persistent, bot-only LibreOffice profile is used (created on first use in
the cache folder). It never clashes with a LibreOffice window the owner has
open, and later runs skip the ~20 s first-start setup. Temp files go to the
cache folder too, never to the system drive's temp folder.
"""
from __future__ import annotations

import logging
import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger(__name__)

_STANDARD_LOCATIONS = (
    Path(r"C:\Program Files\LibreOffice\program\soffice.exe"),
    Path(r"C:\Program Files (x86)\LibreOffice\program\soffice.exe"),
    Path("/usr/bin/soffice"),
    Path("/usr/local/bin/soffice"),
    Path("/Applications/LibreOffice.app/Contents/MacOS/soffice"),
)
# A conversion can fail if the previous LibreOffice process is still closing
# down on the shared profile; one short retry covers that.
_RETRY_DELAY_SECONDS = 3


class LibreOfficeError(Exception):
    """LibreOffice is missing or a conversion failed."""


def find_soffice(configured_path: str = "") -> Path:
    """Locate soffice: config value, then SOFFICE_PATH env var, PATH, standard folders."""
    candidates: list[Path] = []
    for value in (configured_path, os.environ.get("SOFFICE_PATH", "")):
        if value.strip():
            candidates.append(Path(value.strip()))
    on_path = shutil.which("soffice")
    if on_path:
        candidates.append(Path(on_path))
    candidates.extend(_STANDARD_LOCATIONS)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise LibreOfficeError(
        "LibreOffice was not found. Install it, or set SOFFICE_PATH in .env "
        "to the full path of soffice.exe."
    )


@dataclass(frozen=True)
class LibreOffice:
    soffice: Path
    work_dir: Path          # holds the bot's LibreOffice profile and temp files
    timeout_seconds: int

    @classmethod
    def from_config(cls, config) -> "LibreOffice":
        return cls(
            soffice=find_soffice(config.libreoffice.soffice_path),
            work_dir=config.resolve(config.paths.cache_dir) / "libreoffice",
            timeout_seconds=config.libreoffice.timeout_seconds,
        )

    def convert(self, source: Path, out_dir: Path, target_format: str) -> Path:
        """Convert `source` and return the converted file's path.

        `target_format` is a --convert-to value, e.g. "xlsx" or
        'pdf:calc_pdf_Export:{"SinglePageSheets":{"type":"boolean","value":"true"}}'.
        """
        if not source.is_file():
            raise LibreOfficeError(f"File to convert does not exist: {source}")
        out_dir.mkdir(parents=True, exist_ok=True)
        extension = target_format.split(":", 1)[0]
        expected = out_dir / f"{source.stem}.{extension}"
        if expected.exists():
            expected.unlink()

        result = self._run(source, out_dir, target_format)
        if result.returncode != 0 or not expected.is_file():
            log.debug("Conversion failed once, retrying in %ss", _RETRY_DELAY_SECONDS)
            time.sleep(_RETRY_DELAY_SECONDS)
            result = self._run(source, out_dir, target_format)
        if result.returncode != 0 or not expected.is_file():
            detail = result.stderr.strip() or result.stdout.strip() or "no output"
            raise LibreOfficeError(
                f"LibreOffice could not convert {source.name} to {extension} "
                f"(exit code {result.returncode}). Details: {detail}"
            )
        return expected

    def _run(self, source: Path, out_dir: Path, target_format: str) -> subprocess.CompletedProcess:
        temp_dir = self.work_dir / "tmp"
        temp_dir.mkdir(parents=True, exist_ok=True)
        # Threaded group calculation can evaluate a row SUM before the formulas it adds up (seen with the
        # Debt Payoff Tracker's month-by-month simulation): single-threaded calc gives Excel's results.
        env = {**os.environ, "TEMP": str(temp_dir), "TMP": str(temp_dir), "TMPDIR": str(temp_dir),
               "SC_NO_THREADED_CALCULATION": "1"}
        command = [
            str(self.soffice),
            f"-env:UserInstallation={(self.work_dir / 'profile').resolve().as_uri()}",
            "--headless", "--norestore", "--nolockcheck",
            "--convert-to", target_format,
            "--outdir", str(out_dir),
            str(source),
        ]
        log.debug("Running LibreOffice: %s", command)
        try:
            result = subprocess.run(command, env=env, capture_output=True, text=True,
                                    timeout=self.timeout_seconds, check=False)
        except subprocess.TimeoutExpired as exc:
            raise LibreOfficeError(
                f"LibreOffice took longer than {self.timeout_seconds}s converting {source.name}"
            ) from exc
        log.debug("LibreOffice exit=%s stdout=%r stderr=%r", result.returncode, result.stdout, result.stderr)
        return result
