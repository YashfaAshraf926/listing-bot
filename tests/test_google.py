"""Google sign-in, Drive client and publish stage, with an in-memory fake Drive (no network)."""
import itertools
import re
import shutil

import pytest
import requests
from google.auth.exceptions import RefreshError, TransportError
from googleapiclient.errors import HttpError

from bot import auth_google
from bot.drive import FOLDER_MIME, SHEET_MIME, Drive, DriveError, escape_query, folder_url, sheet_copy_url
from bot.generators.package import SourceFiles
from bot.generators.products import find_entry
from bot.layout import ProductFolder
from bot.publish import LINKS_FILE_NAME, check_link_opens, publish_package
from bot.thankyou import verify_thank_you_pdf

KEYWORD = "monthly budget spreadsheet"


# --- a tiny in-memory Drive -----------------------------------------------------------

class _Request:
    def __init__(self, fn):
        self.fn = fn

    def execute(self, num_retries=0):
        return self.fn()


class FakeDrive:
    """Implements the few Drive v3 calls the bot uses."""

    def __init__(self):
        self.files_store: dict[str, dict] = {}
        self.permissions_store: dict[str, list] = {}
        self.ids = (f"id{n:03d}" for n in itertools.count())
        self.creates = self.updates = 0
        self.fail_next_with: Exception | None = None

    def _maybe_fail(self):
        if self.fail_next_with:
            error, self.fail_next_with = self.fail_next_with, None
            raise error

    # files()
    def files(self):
        return self

    def list(self, q, **_):
        def run():
            self._maybe_fail()
            if "name = '" not in q:                          # list_files: everything in a folder
                parent = re.search(r"'([^']*)' in parents", q).group(1)
                return {"files": [f for f in self.files_store.values() if parent in f["parents"]
                                  and f["mimeType"] != "application/vnd.google-apps.folder"
                                  and not f.get("trashed")]}
            name = re.search(r"name = '((?:[^'\\]|\\.)*)'", q).group(1).replace("\\'", "'").replace("\\\\", "\\")
            parent = re.search(r"'([^']*)' in parents", q).group(1)
            mime = re.search(r"mimeType = '([^']*)'", q)
            found = [f for f in self.files_store.values() if f["name"] == name and parent in f["parents"]
                     and (not mime or f["mimeType"] == mime.group(1)) and not f.get("trashed")]
            return {"files": found}
        return _Request(run)

    def create(self, body, media_body=None, fields=None):
        def run():
            self._maybe_fail()
            self.creates += 1
            file_id = next(self.ids)
            mime = body.get("mimeType") or media_body.mimetype()
            self.files_store[file_id] = {"id": file_id, "name": body["name"], "parents": body["parents"],
                                         "mimeType": mime, "webViewLink": f"https://drive.example/{file_id}"}
            return self.files_store[file_id]
        return _Request(run)

    def update(self, fileId, media_body=None, fields=None, body=None, addParents=None, removeParents=None):
        def run():
            self._maybe_fail()
            self.updates += 1
            meta = self.files_store[fileId]
            meta.update(body or {})
            if addParents:
                meta["parents"] = [p for p in meta["parents"] if p != removeParents] + [addParents]
            return meta
        return _Request(run)

    # permissions()
    def permissions(self):
        return _Permissions(self)


class _Permissions:
    def __init__(self, drive):
        self.drive = drive

    def list(self, fileId, fields=None):
        return _Request(lambda: {"permissions": list(self.drive.permissions_store.get(fileId, []))})

    def create(self, fileId, body, fields=None):
        return _Request(lambda: self.drive.permissions_store.setdefault(fileId, []).append(body) or {"id": "p"})


def _drive(fake, provider=None):
    return Drive(provider or (lambda force: object()), service=fake)


# --- sign-in ----------------------------------------------------------------------------

class _Creds:
    def __init__(self, valid=False, expired=True, refresh_token="r", refresh_error=None):
        self.valid, self.expired, self.refresh_token = valid, expired, refresh_token
        self.scopes = auth_google.SCOPES
        self._refresh_error = refresh_error

    def refresh(self, _request):
        if self._refresh_error:
            raise self._refresh_error
        self.valid = True

    def to_json(self):
        return "{}"


def test_no_token_and_not_interactive_gives_clear_message(tmp_path):
    with pytest.raises(auth_google.GoogleAuthError, match="python -m bot.auth_google"):
        auth_google.get_credentials(interactive=False, token_path=tmp_path / "t.json")


def test_valid_token_is_used_without_sign_in(tmp_path, monkeypatch):
    monkeypatch.setattr(auth_google, "_load_token", lambda p: _Creds(valid=True, expired=False))
    monkeypatch.setattr(auth_google, "sign_in", lambda *a, **k: pytest.fail("should not sign in"))
    assert auth_google.get_credentials(token_path=tmp_path / "t.json").valid


def test_expired_7_day_token_opens_sign_in_again(tmp_path, monkeypatch):
    token = tmp_path / "t.json"
    token.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(auth_google, "_load_token",
                        lambda p: _Creds(refresh_error=RefreshError("invalid_grant: Token has been expired")))
    calls = []
    monkeypatch.setattr(auth_google, "sign_in", lambda reason, **k: calls.append(reason) or "new-creds")
    assert auth_google.get_credentials(token_path=token) == "new-creds"
    assert "7 days" in calls[0]
    assert not token.exists()                         # the dead token is removed


def test_refresh_without_internet_is_a_clear_error(tmp_path, monkeypatch):
    monkeypatch.setattr(auth_google, "_load_token", lambda p: _Creds(refresh_error=TransportError("offline")))
    with pytest.raises(auth_google.GoogleAuthError, match="internet"):
        auth_google.get_credentials(token_path=tmp_path / "t.json")


def test_missing_key_file_is_explained(tmp_path):
    with pytest.raises(auth_google.GoogleAuthError, match="credentials.json"):
        auth_google.sign_in(secret_path=tmp_path / "credentials.json", token_path=tmp_path / "t.json")


def test_only_the_drive_file_scope_is_requested():
    assert auth_google.SCOPES == ["https://www.googleapis.com/auth/drive.file"]


# --- Drive client ------------------------------------------------------------------------

def test_query_escaping():
    assert escape_query("Bob's \\ files") == "Bob\\'s \\\\ files"


def test_folders_are_reused(tmp_path):
    fake = FakeDrive()
    drive = _drive(fake)
    a = drive.ensure_folder("Listing Bot Products")
    assert drive.ensure_folder("Listing Bot Products") == a
    assert fake.creates == 1
    assert fake.files_store[a]["mimeType"] == FOLDER_MIME


def test_reupload_updates_in_place_so_links_never_change(tmp_path):
    fake = FakeDrive()
    drive = _drive(fake)
    file = tmp_path / "Blank.xlsx"
    file.write_bytes(b"xlsx")
    first = drive.upload(file, "root", name="Blank", convert_to=SHEET_MIME)
    second = drive.upload(file, "root", name="Blank", convert_to=SHEET_MIME)
    assert first["id"] == second["id"] and fake.creates == 1 and fake.updates == 1
    assert first["mimeType"] == SHEET_MIME


def test_sharing_is_added_once(tmp_path):
    fake = FakeDrive()
    drive = _drive(fake)
    drive.share_anyone_with_link("id1")
    drive.share_anyone_with_link("id1")
    assert fake.permissions_store["id1"] == [{"type": "anyone", "role": "reader"}]


def test_sign_in_expiring_mid_run_signs_in_again_and_retries(tmp_path):
    fake = FakeDrive()
    forced = []
    drive = Drive(lambda force: forced.append(force), service=fake)
    drive._build = lambda force_new_sign_in: (forced.append(force_new_sign_in), fake)[1]
    fake.fail_next_with = RefreshError("invalid_grant")
    assert drive.ensure_folder("Listing Bot Products")
    assert forced[-1] is True


def test_drive_errors_become_clear_messages(tmp_path):
    fake = FakeDrive()
    drive = _drive(fake)
    response = type("R", (), {"status": 403, "reason": "storageQuotaExceeded"})()
    fake.fail_next_with = HttpError(response, b'{"error": {"message": "quota"}}')
    with pytest.raises(DriveError, match="HTTP 403"):
        drive.ensure_folder("x")
    fake.fail_next_with = TransportError("no network")
    with pytest.raises(DriveError, match="internet"):
        drive.ensure_folder("x")
    with pytest.raises(DriveError, match="not found"):
        drive.upload(tmp_path / "missing.png", "root")


# --- buyer link check ---------------------------------------------------------------------

class _Session:
    """/copy -> Google sign-in page (as Google really does); /edit -> the sheet if shared."""

    def __init__(self, status=200, error=None, shared=True):
        self.status, self.error, self.shared = status, error, shared

    def get(self, url, **_):
        if self.error:
            raise self.error
        if url.endswith("/copy"):
            final = "https://accounts.google.com/v3/signin/identifier"
        else:
            final = url if self.shared else "https://accounts.google.com/v3/signin/identifier"
        return type("Resp", (), {"status_code": self.status, "url": final})()


def test_link_check():
    url = "https://docs.google.com/spreadsheets/d/abc/copy"
    assert check_link_opens(url, _Session(200)) == 200
    with pytest.raises(DriveError, match="did not open"):
        check_link_opens(url, _Session(404))
    with pytest.raises(DriveError, match="internet"):
        check_link_opens(url, _Session(error=requests.ConnectionError("down")))
    with pytest.raises(DriveError, match="not visible to buyers"):
        check_link_opens(url, _Session(shared=False))


# --- publish stage end to end (fake Drive) -----------------------------------------------------

def _source_files(tmp_path, blank_wb, sample_wb):
    layout = ProductFolder(tmp_path / "Monthly Budget Spreadsheet").create()
    blank = layout.blank_dir / "Monthly Budget Spreadsheet - Blank.xlsx"
    sample = layout.sample_dir / "Monthly Budget Spreadsheet - Sample.xlsx"
    blank_wb.save(blank)
    sample_wb.save(sample)
    for path in (layout.hero, layout.hero_full, layout.video):
        path.write_bytes(b"x")
    for n in range(1, 11):
        (layout.images_dir / f"{n:02d}_X.png").write_bytes(b"x")
    return SourceFiles(layout.root, blank, sample, layout.hero, layout.hero_full)


def _id(fake, name, parent=None):
    return next(f["id"] for f in fake.files_store.values() if f["name"] == name and not f.get("trashed")
                and (parent is None or parent in f["parents"]))


def _path(fake, file_id):
    """Folder path of a fake Drive file, e.g. 'Listing Bot Products/X/02 Listing Images/01.png'."""
    parts, meta = [], fake.files_store[file_id]
    while True:
        parts.append(meta["name"])
        parent = meta["parents"][0]
        if parent not in fake.files_store:
            return "/".join(reversed(parts))
        meta = fake.files_store[parent]


def test_publish_builds_links_pdf_and_uploads_everything(tmp_path, config, blank_wb, sample_wb):
    source = _source_files(tmp_path, blank_wb, sample_wb)
    fake = FakeDrive()
    checked = []
    result = publish_package(KEYWORD, config, source, drive=_drive(fake), link_checker=checked.append)

    blank_id = _id(fake, source.blank.stem)
    assert result.copy_url == sheet_copy_url(blank_id) == checked[0]
    assert fake.files_store[blank_id]["mimeType"] == SHEET_MIME
    assert fake.permissions_store[blank_id] == [{"type": "anyone", "role": "reader"}]   # Viewer, never Editor
    verify_thank_you_pdf(result.thank_you_pdf, result.copy_url)
    layout = ProductFolder(source.folder)
    links = (layout.notes_dir / LINKS_FILE_NAME).read_text(encoding="utf-8")
    assert result.sheet_url in links and result.copy_url in links and result.folder_url in links
    assert result.thank_you_pdf.parent == layout.buyer_dir

    # Drive mirrors the local folder structure
    product = "Listing Bot Products/Monthly Budget Spreadsheet"
    expected = {
        f"{product}/01 Source Files/Blank/{source.blank.stem}",
        f"{product}/01 Source Files/Sample/{source.sample.stem}",
        f"{product}/03 Video/Listing_Video.mp4",
        f"{product}/04 Hero Images/hero.png", f"{product}/04 Hero Images/hero_full.png",
        f"{product}/05 Buyer Download/Thank-You-For-Purchase.pdf",
        f"{product}/06 Notes/{LINKS_FILE_NAME}",
    } | {f"{product}/02 Listing Images/{n:02d}_X.png" for n in range(1, 11)}
    files = {_path(fake, f["id"]) for f in fake.files_store.values() if f["mimeType"] != FOLDER_MIME}
    assert files == expected
    assert len([n for n in result.uploaded if n.startswith("02 Listing Images/")]) == 10


def test_publish_rerun_never_duplicates(tmp_path, config, blank_wb, sample_wb):
    source = _source_files(tmp_path, blank_wb, sample_wb)
    fake = FakeDrive()
    first = publish_package(KEYWORD, config, source, drive=_drive(fake), link_checker=lambda u: 200)
    count = len(fake.files_store)
    second = publish_package(KEYWORD, config, source, drive=_drive(fake), link_checker=lambda u: 200)
    assert len(fake.files_store) == count
    assert first.copy_url == second.copy_url


def test_old_drive_layout_is_moved_and_buyer_link_kept(tmp_path, config, blank_wb, sample_wb):
    """A product uploaded by the old bot (flat folder, images/, old names) is re-sorted in place."""
    source = _source_files(tmp_path, blank_wb, sample_wb)
    fake = FakeDrive()
    drive = _drive(fake)
    root = drive.ensure_folder("Listing Bot Products")
    product = drive.ensure_folder("Monthly Budget Spreadsheet", root)
    old_images = drive.ensure_folder("images", product)
    layout = ProductFolder(source.folder)
    old = {}
    for name, parent, mime in ((source.blank.stem, product, SHEET_MIME), (source.sample.stem, product, SHEET_MIME),
                               ("hero.png", product, "image/png"), ("Etsy_Listing_Video.mp4", product, "video/mp4"),
                               ("Thank-You-For-Purchase.pdf", product, "application/pdf"),
                               ("links.txt", product, "text/plain"),
                               ("Etsy_Listing_Image_01_Main_Thumbnail.png", old_images, "image/png")):
        old[name] = name.replace(" ", "_")
        fake.files_store[old[name]] = {"id": old[name], "name": name, "parents": [parent], "mimeType": mime,
                                       "webViewLink": f"https://drive.example/{old[name]}"}
    fake.permissions_store[old[source.blank.stem]] = [{"type": "anyone", "role": "reader"}]

    result = publish_package(KEYWORD, config, source, drive=drive, link_checker=lambda u: 200)

    assert result.copy_url == sheet_copy_url(old[source.blank.stem])            # the buyer link never changes
    paths = {_path(fake, fid) for fid in old.values() if not fake.files_store[fid].get("trashed")}
    base = "Listing Bot Products/Monthly Budget Spreadsheet"
    assert paths == {f"{base}/01 Source Files/Blank/{source.blank.stem}",
                     f"{base}/01 Source Files/Sample/{source.sample.stem}",
                     f"{base}/04 Hero Images/hero.png", f"{base}/03 Video/Listing_Video.mp4",
                     f"{base}/05 Buyer Download/Thank-You-For-Purchase.pdf", f"{base}/06 Notes/links.txt"}
    assert fake.files_store[old_images]["name"] == "02 Listing Images"         # folder renamed, same ID
    assert fake.files_store["Etsy_Listing_Image_01_Main_Thumbnail.png"]["trashed"]   # replaced by 01_X.png
    live = [f for f in fake.files_store.values() if old_images in f["parents"] and not f.get("trashed")]
    assert sorted(f["name"] for f in live) == [f"{n:02d}_X.png" for n in range(1, 11)]
    assert layout.video.is_file()


def test_owner_files_in_the_product_folder_are_never_touched(tmp_path, config, blank_wb, sample_wb):
    source = _source_files(tmp_path, blank_wb, sample_wb)
    fake = FakeDrive()
    publish_package(KEYWORD, config, source, drive=_drive(fake), link_checker=lambda u: 200)
    product_id = _id(fake, "Monthly Budget Spreadsheet")
    fake.files_store["notes"] = {"id": "notes", "name": "Owner notes.txt", "parents": [product_id],
                                 "mimeType": "text/plain"}
    publish_package(KEYWORD, config, source, drive=_drive(fake), link_checker=lambda u: 200)
    assert not fake.files_store["notes"].get("trashed") and fake.files_store["notes"]["parents"] == [product_id]


def test_publish_refuses_when_files_are_missing(tmp_path, config, blank_wb, sample_wb):
    source = _source_files(tmp_path, blank_wb, sample_wb)
    shutil.rmtree(ProductFolder(source.folder).images_dir)
    with pytest.raises(DriveError, match="Run the full pipeline"):
        publish_package(KEYWORD, config, source, drive=_drive(FakeDrive()), link_checker=lambda u: 200)


def test_printable_buyer_folder_moves_into_blank_and_keeps_its_link(tmp_path, config):
    keyword = "printable calendar"
    builder = find_entry(keyword)
    layout = ProductFolder(tmp_path / builder.name).create()
    source = builder.expected(layout.root)
    for path in (*source.deliverables, source.hero, source.hero_full, layout.video):
        path.write_bytes(b"x")
    for n in range(1, 11):
        (layout.images_dir / f"{n:02d}_X.png").write_bytes(b"x")
    fake = FakeDrive()
    drive = _drive(fake)
    product = drive.ensure_folder(builder.name, drive.ensure_folder("Listing Bot Products"))
    old_buyer = drive.ensure_folder("Buyer files", product)
    fake.permissions_store[old_buyer] = [{"type": "anyone", "role": "reader"}]

    result = publish_package(keyword, config, source, drive=drive, link_checker=lambda u: 200)

    assert result.copy_url == folder_url(old_buyer)                         # same view-only link
    assert fake.files_store[old_buyer]["name"] == "Blank"
    assert _path(fake, old_buyer).endswith(f"{builder.name}/01 Source Files/Blank")
    assert fake.permissions_store[old_buyer] == [{"type": "anyone", "role": "reader"}]
    in_blank = sorted(f["name"] for f in fake.files_store.values() if old_buyer in f["parents"])
    assert in_blank == sorted(p.name for p in (source.blank, *source.extras))  # only blank PDFs are shared


def test_printable_with_a_tracker_links_its_google_sheet(tmp_path, config):
    """A printable with a companion workbook (savings tracker): the workbook becomes a view-only Google Sheet and
    its /copy link is the buyer link; the printables folder stays shared and is listed in links.txt."""
    keyword = "savings challenge printable"
    builder = find_entry(keyword)
    layout = ProductFolder(tmp_path / builder.name).create()
    source = builder.expected(layout.root)
    for path in (*source.deliverables, source.hero, source.hero_full, layout.video):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")
    for n in range(1, 11):
        (layout.images_dir / f"{n:02d}_X.png").write_bytes(b"x")
    fake = FakeDrive()

    result = publish_package(keyword, config, source, drive=_drive(fake), link_checker=lambda u: 200)

    tracker = next(f for f in fake.files_store.values() if f["mimeType"] == SHEET_MIME)
    assert tracker["name"] == builder.theme_blanks(layout.root)["Savings Challenge Tracker"].stem
    assert result.copy_url == sheet_copy_url(tracker["id"])
    assert fake.permissions_store[tracker["id"]] == [{"type": "anyone", "role": "reader"}]
    blank_id = next(i for i, f in fake.files_store.items() if f["name"] == "Blank" and f["mimeType"] == FOLDER_MIME)
    assert fake.permissions_store[blank_id] == [{"type": "anyone", "role": "reader"}]   # printables stay shared
    links = (layout.notes_dir / LINKS_FILE_NAME).read_text(encoding="utf-8")
    assert "Google Sheet (tracker" in links and folder_url(blank_id) in links


def test_missing_fonts_ignores_spaces_in_embedded_names():
    from bot.publish import missing_fonts
    used = {"MUFUZY+CormorantGaramond-Bold", "MUFUZY+Figtree-Regular"}
    assert missing_fonts(("Cormorant Garamond", "Figtree"), used) == []
    assert missing_fonts(("Playfair",), used) == ["Playfair"]
