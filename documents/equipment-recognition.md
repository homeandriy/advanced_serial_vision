# OCR recognition and equipment registration

## Actor and objective

A local operator processes equipment-label photographs and records the recognized
serial numbers or MAC addresses. The application has no network account or role
model in v0.1.0; the Windows user who launches it is the operator.

## Inputs

- A selected local image folder and an image inside it.
- A local RapidOCR engine and optional manually corrected OCR text.
- On first run, explicit license acceptance and a selected image folder.
- A model, operation (`receipt` or `issue`), optional contract number, and date/time.

## Flow and state changes

Warehouse extension: opening the application remains anonymous. Opening Warehouses
requires a separate application account; the first local account is administrator.
Shared RDP clients use one explicitly configured loopback warehouse service and
never open its database files. First-administrator setup on that service also
requires the bootstrap key held by the Windows administrator. New accounts receive
temporary passwords, must replace them at first login, and cannot use warehouse
operations or API tokens until replacement. Roles are storekeeper (assigned
warehouses), manager (all warehouses) and administrator (also users/API/translations).
Receipts, issues and transfers are an immutable serial-number ledger, separate
from existing equipment records. Transfers update both sides atomically; stock
cannot become negative or place one serial on two warehouses. Responsible-person
changes are historical, and Excel import validates the complete batch before commit.
Existing local equipment operations remain unchanged and do not grant warehouse
access. See warehouse-accounting.md for the full permission and RDP contract.

1. The operator selects a photo from its dated preview card. OCR and barcode recognition start automatically; their result fields stay locked until the processing finishes. The original photo is processed first with the previous decoder. If it yields no barcode, enabled fallback strategies try right-angle rotations and then moderate contrast/sharpness enhancement. OCR keeps a sufficiently clear original result; weak results are compared with the enabled temporary variants using label and code evidence. A barcode result from the original photo takes priority over processed candidates. When a blurred Code 128 cannot be decoded directly, the barcode panel also identifies serial/MAC-like values read from its printed label as `Label text (OCR)`. The source photo remains unchanged.
2. Settings has two independent checkboxes for automatic right-angle rotations and enhancement of low-contrast or soft photos. Both are enabled by default; disabling both restores original-only recognition. OCR and barcode processing create temporary in-memory variants only. Strong perspective distortion, clipped bars, and true motion blur can destroy information that processing cannot recover; operators must still verify values or retake photos.
3. The operator can generate a QR code or a Code 128 barcode from the current serial/MAC/text field before saving, or from the compact QR/barcode actions of an existing equipment row. Preview titles identify the code value; barcode titles also identify the Code 128 technology. The preview may be saved as a PNG named `qrcode_<sanitized-code>_<H_M_d_m_Y>.png` or `barcode_<sanitized-code>_<H_M_d_m_Y>.png`; generating or saving a code never changes the equipment record.
4. The operator corrects text, selects a model and saves a new equipment record.
5. The SQLite transaction stores the immutable source-photo path reference and the
   operation data. The UI refreshes the equipment list and statistics.
6. AI recognition runs only when the operator explicitly presses the AI-recognition
   button after selecting both a photo and an AI profile. The prepared image is sent
   to the chosen provider; its API key is retrieved only from the operating-system
   credential store and is never persisted in SQLite.
7. The operator may choose a system, light or dark theme and one button/tab icon
   style: system, modern, classic, Windows 98, or Ubuntu 22. The non-system styles are bundled local SVG sets under `assets/icons/` and apply to buttons and tabs. System theme follows
   the OS at application startup; explicit operator choice is retained locally.
8. When editing an existing record, the operator can open safe API request examples without a Bearer key, or select Copy record. Copy opens a prefilled create form and saving it creates a new record without changing the source record.
9. The Scan tab is placed immediately before API integrations. The operator explicitly starts and can explicitly stop a local camera, reviews its preview, and explicitly requests a still frame. Switching away from the Scan tab automatically stops the camera. The frame is processed locally for QR and 1D/2D barcodes, then removed; neither video nor frames are sent to a network service.
10. The operator creates, edits, or deletes equipment models, including their type and
   service. The models table shows each model usage count and supports sorting by
   name and numeric usage count. A model still cannot be deleted while equipment
   records reference it. The operator can import models from an XLSX worksheet named Models or Моделі with name, device_type and service columns. Only modem/tuner and internet/television are accepted; malformed rows are skipped and duplicate combinations remain unchanged.
11. Selecting a photo runs local OCR and barcode recognition together. A single Retry
   recognition action repeats both stages; the UI names the current stage and offers
   cooperative cancellation, without implying that an in-progress OCR library call
   can be terminated instantly. The source image and equipment records are never
   changed by retrying or cancelling recognition.
12. The photo preview toolbar groups Open image, Photo editor and Rotate clockwise
   beside the selected photo, with Fit and 100% controls aligned at the far end.
   The photo preview offers wheel zoom. Fit recalculates on
   panel resize, and both splitters retain their sizes in per-user settings. Dated
   photo cards adapt their column count to the available width. Refresh preserves
   visible selection; moving to a page without the selected photo clears the
   selection and old recognition results, so destructive actions cannot target a
   hidden photo.
13. Equipment filters have visible labels and wrap into a compact grid. Edit remains
   the prominent row action; source image, generated codes and Delete are in a
   secondary actions menu with Delete separated from ordinary actions. Settings
   use one Save action and a visible unsaved-changes state for interface, folder,
   appearance, recognition and local API options. Validation runs before saving.
14. The operator may open the selected photo in a separate, non-destructive image
   editor. A drag rectangle or numeric coordinates select a crop. The selected
   rectangle has eight drag handles for resizing from edges or corners and can
   be moved inside the photo; its numeric X, Y, width and height fields update
   with each adjustment and remain available for keyboard-only editing. A handle
   above the photo rotates the whole working image to an arbitrary angle with a
   live preview; entering degrees and applying them is the keyboard alternative.
   Rotation clears the crop rectangle because the image coordinates change.
   Rotation, resize and optional brightness, contrast, color and sharpness adjustments affect only
   the editor's in-memory working image. Reset restores the source. Recognize
   exports a temporary snapshot and runs local OCR and barcode recognition into
   separate result fields. A third field runs AI only if the operator explicitly
   chooses an AI profile before pressing Recognize; choosing no profile never
   makes a network request. The snapshot and source image are not registered as
   equipment and the source file is never overwritten.

## Validation and guards

- Photo indexing and thumbnail decoding run in a cooperatively cancellable background
  worker. Pagination reuses the catalog snapshot; Refresh rescans it. Thumbnail PNGs
  use a bounded LRU cache keyed by path, modification time and size. Only the newest
  requested page can update the screen. Refresh retains a still-visible selection;
  page changes clear it immediately. Corrupt thumbnails leave a selectable card.
  Statistics aggregation and camera-frame decoding also run outside the UI thread;
  outdated statistics replies are ignored, and temporary camera frames are removed
  by the worker even when decoding fails.

- Settings are validated by the application service and saved in one SQLite
  transaction. API reconfiguration participates in the operation: if applying the
  new configuration or committing the transaction fails, persisted settings are
  rolled back and the previous API configuration is restored. A restoration error
  is reported explicitly; the form remains dirty after any failed save. Theme,
  folder and language UI updates happen only after the operation succeeds.

- Closing the main window or choosing Exit stops the camera, update timers and local
  API, requests cooperative worker cancellation, and keeps the Qt event loop alive
  until running workers finish. It then exits and releases the single-instance lock.
- AI results are tied to the selected photo generation and profile. Changing or
  clearing the photo discards stale replies and clears the previous AI result.
- Unreadable photos produce recognition feedback and release the busy state;
  operators can retry or select another photo without restarting the application.
- Desktop and API writes require non-empty text, a valid operation, an existing
  model, a valid timestamp and a contract of at most 20 characters. Missing records
  return API 404; malformed payloads return 422. An omitted source-photo path on
  creation means no photo; on update it preserves the existing reference.
- Date filters include the entire final local day, including fractional seconds,
  and exclude the next local midnight, also on daylight-saving transition days.
- Equipment filter labels are associated with their controls and have localized
  accessible names for keyboard and assistive-technology users.

- Image paths must resolve inside the selected image folder.
- A record requires non-empty recognized text and a known model.
- QR and Code 128 generation require non-empty text. The generated preview uses only the value currently entered by the operator; it is not persisted unless the operator explicitly saves its PNG.
- Model type and service are stable codes. A model is unique by name, type and service.
- A missing source photo is not a reason to delete its related equipment record.
- Deleting a photo, equipment record or model requires a confirmation. A model with
  related equipment records is protected by the database foreign-key constraint.
- CSV export uses every currently filtered record, including all paginated pages, and Windows-1251 encoding for Microsoft Excel compatibility.
- Contract number is limited to 20 characters. Equipment timestamps are stored in UTC and interpreted in Europe/Kyiv for input, filters and display.
- The image catalog is recursive but accepts only supported image files that still resolve inside the selected root folder.
- Camera capture is disabled until a camera is explicitly started. A missing, denied or unavailable camera leaves the Scan tab usable and shows the OS-provided reason.

## Audit and future events

v0.1.0 has no user identity or audit table. Future record creation, update and
deletion must emit local audit events with timestamp, record ID, action and actor
identity when authentication is introduced.

## UI outcome

The image area shows paged preview cards grouped by photo date. The operator sees
the selected photo and editable OCR text, receives clear errors when OCR or a
directory is unavailable, and can subsequently find the record through the
equipment filters and statistics screen. The application menu provides File,
Edit, View and Help actions. Settings retain grouped sections but save their
editable options together; AI-profile CRUD remains a separate immediate action.
The update source is not displayed or editable.

## Local diagnostics and updates

Both built-in update downloaders require a SHA-256 digest containing exactly 64
hexadecimal characters. A missing or malformed digest blocks the download before
any network request or file creation and shows a localized error. A checksum
mismatch removes the rejected downloaded file and never starts an installer.

The standalone Tk updater detects the Windows UI language on startup (Ukrainian,
English or Polish, with Ukrainian fallback) and offers an Automatic/system option
and explicit language choices. Switching language updates controls, the current
status and the process log without interrupting a download. Its embedded updater
translations mirror the updater keys in `serial_vision.i18n.TEXT`, verified by tests,
so the recovery script still works independently of the installed application.
Recognition, image validation and AI errors use stable translation keys, rendered
in the interface language at the presentation boundary. Local API authentication
and rate-limit errors use the application's configured language while retaining
the same HTTP statuses and JSON response structure. Startup-log retries are logged
in the selected interface language.

Advanced Serial Vision uses its own per-user application-data directory under the `homeandriy` organization, separate from the previous application. Startup attempts to write timestamped records to `startup.log` in that directory. If the OS denies access, startup continues without writing the log, retries once after the window appears, and shows the operator a modal message with the exact log folder and OS error. The Help menu can open that file when available. The fixed official GitHub repository is checked in a worker thread one minute after startup, every four hours while the application remains open, and on demand. When a newer release exists, the operator sees a dialog with the release changelog and may install it now or choose Later; choosing Later makes no download or installation and suppresses repeated automatic prompts for that version during the current session. A manual check can still show the release. The update progress window displays the source URL, three steps and a real 0–50% download progress value, then preparation/verification through 75% and application hand-off at 100%. Its technical log is always visible below the progress bar and can also be opened as a file; update logs older than five days are removed. On Windows, the installed EXE offers Download and install. The newer EXE is downloaded to a temporary folder and verified against its SHA-256 release digest while the application remains open. Only after successful verification does the application start the visible Inno Setup installer with its log directed to the update-log file, then exits so the installer can replace its executable without a process lock. The installer launches the installed application at the end of a completed interactive installation. A per-user lock prevents a second application window from starting while an instance is active. The installer uses the stable AppId and does not touch per-user SQLite data. On the next start, forward-only SQLite migrations are applied transactionally using PRAGMA user_version; migrations never delete or recreate the database. On Ubuntu and other supported Linux desktops, the dialog offers Download DEB. The checked DEB file is saved to the user's Downloads directory when available and opened in the OS package installer; that installer requests privileges and handles any need to close the application. Other platforms can open the published release page.
Packaged builds carry `VERSION` inside the bundle and never rely on their current working directory to show the installed version or check updates.

## Scalability and statistics

Statistics are aggregated by SQLite in a single consistent read transaction.
The local Europe/Kyiv date is computed before grouping so UTC midnight and DST
transitions retain their existing semantics; only grouped counts are fetched.

The photo catalog is paged at 48 files. Equipment becomes paged at 100 rows only after 5,000 filtered rows, while export remains complete. Statistics aggregate receipt and issue operations, services and models in Europe/Kyiv and offer daily and monthly views.


## Local BAS API integration

### Actors, access and state

A BAS integration running on the same workstation can call the optional REST API at
`http://127.0.0.1:<port>/api/v1`. It is disabled by default and never binds to a
network interface. The operator enables it in Settings → API integrations and selects a port (default
`4556`). The API tab remains available as a connection guide when the server is off.
The overview shows actual runtime state, loopback URL, setup steps and copyable
requests containing only a token placeholder. Configure opens the API section in
Settings; changes still use the existing atomic Save action. Key management and
audit require an enabled local API and an authorized operator; logout clears these
tables. Shared RDP mode directs administrators to warehouse token management and
never enables the classic API. Language selection belongs to Appearance alongside
theme and icon style; saving applies the language on the next application start.
A sun-with-clouds / moon-with-stars button toggles the explicit light/dark choice;
the System option remains in the theme selector. Theme changes use the same Save
action and apply immediately after a successful save.
Each issued key receives its own request interval: 200 ms (5/s), 500 ms (default,
2/s), 1 s, or 2 s. Changing API enablement or port restarts the local server.

The operator creates a Bearer key with a required name, optional note and optional
expiry timestamp. The raw key is shown once in a copyable dialog; only its SHA-256
hash and non-secret prefix are stored. A key cannot be viewed again; replacement
means issuing another key. The operator can revoke a key at any time. Expired or
revoked keys cannot authorize requests.

### API contract and validation

Every endpoint except `GET /api/v1/health` requires `Authorization: Bearer <key>`.
The rate limit is enforced per active key. `GET /models`, `POST /models`,
`PATCH /models/{id}`, `DELETE /models/{id}` and matching `/equipment` endpoints
use the same validation and database rules as the desktop UI. Model deletion is
protected while equipment uses it. Equipment write payloads use stable codes
`receipt`/`issue`, `modem`/`tuner`, `internet`/`television` and ISO 8601 timestamps.
OpenAPI is available at `/api/v1/openapi.json`; `/api/v1/docs` contains BAS/1C
request examples.

Equipment responses do not disclose the local `source_image_path`; they expose
only `source_image_name`, the file name with its extension. An authorized
integration first calls `GET /api/v1/image/check/{record_id}` to learn whether
the source file is still present and to receive its name. `record_id` is the
`id` of an equipment record, never the `device_model_id`. It may then call
`POST /api/v1/image/get` with `{ "record_id": <record_id> }`. When the file is
available, the API responds with its original image bytes, `Content-Type`, and
an RFC-compatible `Content-Disposition` attachment filename. BAS can save or
stream that response without receiving a workstation path. A missing record
returns 404; a missing, unreadable, or non-file source image returns 409. Both
routes require the same Bearer key, per-key rate limit, and audit entry as the
equipment routes.

An integration can generate a machine-readable code for an existing equipment
record without accessing its source photo: `POST /api/v1/code/get` with
`{ "record_id": <record_id>, "type": "qrcode" }` or
`{ "record_id": <record_id>, "type": "barcode" }`. Here `record_id` is the
equipment record `id`, never `device_model_id`. The API creates the PNG from that
record's `recognized_text` and returns its bytes with `Content-Type: image/png`
and an attachment `Content-Disposition` filename matching the desktop naming
rule. `barcode` uses Code 128. The generated code is not stored in the database.

### Audit and expected UI

Each HTTP request records its timestamp, authenticated key (when known), method,
path, status code and local client address in the local audit log. The API
integration UI lists keys without exposing secrets and supports issuing, copying
the newly issued secret, revoking keys and viewing recent API operations.
