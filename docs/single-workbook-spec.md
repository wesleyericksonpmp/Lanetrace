# Single-Workbook Plans: Spec

**Status:** Built in 4.18.0 and 4.18.1 (2026-11-18). Build notes and test results in section 16
**Target:** Lanetrace 4.18
**Date:** 2026-11-05, updated 2026-11-18

## 1. Problem

A plan in Lanetrace lives in up to three places today:

| File | Holds | Written when |
|---|---|---|
| The user's workbook (for example `Intake-Approach_Lanetrace.xlsx`) | The plan as imported | The user edits it in Excel |
| `program-timeline.data.xlsx` | Lanetrace's copy of the last import | A file is imported with a folder linked |
| `program-timeline.state.json` | Settings, plus edits made in Lanetrace (overlay) | Anything changes in Lanetrace |

Without a linked folder, the settings and edits live only in the browser's storage.

What goes wrong:

- **Edits made in Excel don't show.** After the first import, Lanetrace reads its own copy. Changes saved in Excel appear only if someone imports the file again.
- **Edits made in Lanetrace never reach Excel.** They sit in the state file's overlay until someone exports a new workbook by hand.
- **A workbook opened on its own looks plain.** The title, colors, blackouts and layout stay behind in the browser or the state file. This is why the intake timeline opened with default colors.
- **Renames lose edits.** Overlay edits are keyed by a hash of Title and Swimlane (`rowKeyFor`). Renaming an item in Excel orphans its Lanetrace edits. `docs/data-format.md` says Row ID is the overlay key, but the code doesn't use it.
- **Hand-offs need a README** to explain which file to edit and how to link the folder.

## 2. Goal

The workbook is the document. One `.xlsx` holds the plan and everything Lanetrace needs to draw it. Opening that file anywhere gives the finished timeline. Edits in either Excel or Lanetrace show up in the other without anyone re-importing.

### Success criteria

1. Open a workbook that Lanetrace saved, in a fresh browser profile: the timeline matches the saved look (title, subtitle, colors, blackouts, Today, layout).
2. Edit a date in Excel and save: Lanetrace updates within 2 seconds, with no re-import.
3. Edit a date in Lanetrace: the workbook on disk has the new date within 2 seconds, or as soon as Excel releases its lock.
4. The same row changed in both places before either saved: Lanetrace shows one prompt naming the row and the field, and loses neither value until the user chooses.
5. Rename an item in Excel: its Lanetrace-only fields (if any remain) and its place in the row order survive.
6. The workbook still opens cleanly in Excel desktop, Excel for the web and Excel on Mac, with the user's own formatting, extra sheets, formulas and column widths unchanged.
7. Existing linked folders (`state.json` plus `data.xlsx`) keep working, with an offer to move to one workbook.

### Non-goals

- Real-time co-editing between two people. That is the CRDT problem, and a plan with field rules is a poor fit for it.
- Any server, account or cloud sync. OneDrive or SharePoint can carry the file; Lanetrace doesn't talk to them.
- Editing CSV, Planner or Smartsheet exports in place. Those keep today's import behavior and can be saved as a Lanetrace workbook.

## 3. How it works for the user

### Open

- **Edge or Chrome (version 133 or later):** File > Open plan (or drop the workbook on the page). Lanetrace asks once for edit access to that file. The header shows the file name and "Live".
- **Next visit:** Lanetrace reopens the same file. If the browser needs permission again, a one-line banner shows "Reconnect", like today's sync folder.
- **Firefox, Safari, or a browser that blocks file access:** opening works read-only as an import, as today. Saving downloads a new workbook with everything inside it (see 7.3).

### Edit

- Edits in Lanetrace save to the workbook automatically, after a short pause (about 1 second after the last change).
- Saves in Excel reload in Lanetrace automatically. A toast reads "Updated from Excel: 3 rows changed".
- While Excel has the workbook open, it usually locks the file. Lanetrace keeps the edits, shows "Waiting for Excel to close Intake-Approach.xlsx", and saves once the lock clears. This uses the existing retry-on-lock behavior.

### Hand off

Send the one workbook, plus `lanetrace.html` if the reader doesn't have it. No README steps.

## 4. What goes inside the workbook

### 4.1 Plan rows

The plan stays on the `TimelineExcel` sheet with the documented columns (`docs/data-format.md`). Lanetrace writes edits into those cells: the same rows and columns the user already edits in Excel. Edits no longer go into a separate overlay.

Lanetrace-only fields that have no column today (row order and hidden state) map to columns: `Shown` already exists, and row order is the sheet's row order.

### 4.2 The `Lanetrace` sheet

A new sheet named `Lanetrace`, set to `state="veryHidden"` in `xl/workbook.xml`. Excel's Unhide menu doesn't list veryHidden sheets ([xlSheetVeryHidden](https://learn.microsoft.com/office/vba/api/excel.xlsheetvisibility)), so people can't break it by accident. Excel desktop keeps it, and its contents, through open, edit and save (tested, see 14). Excel for the web supports the VeryHidden state in its own scripting API ([Excel.SheetVisibility](https://learn.microsoft.com/javascript/api/excel/excel.sheetvisibility)), which suggests it keeps the sheet too, but that still needs a manual test (11).

Find the sheet by name through `xl/workbook.xml` and its relationships, never by part path: Excel renamed the added part from `sheet_lanetrace.xml` to `sheet4.xml` on its first save, and turned inline strings into shared strings. The existing reader already handles both string forms.

| Cell | Holds |
|---|---|
| A1 | `lanetrace-workbook` (marker) |
| B1 | Format version, starting at `1` |
| A2 | Lanetrace version that last saved, for example `4.18.0` |
| A3 | Saved at (ISO time) |
| A5 down | Settings JSON, split into chunks of 30,000 characters (Excel's cell limit is 32,767) |
| D5 down | Row fingerprints: Row ID in column D, hash in column E (see 6) |

Settings saved here are the display settings: title, subtitle, theme pack, density, width, packing, milestone placement, label settings, Today, blackouts, legend, lane colors, lane text colors, lane order, hidden lanes, collapsed lanes, and the Data view column layout. Not saved here: `dataOverlay`, `addedItems` and `deletedKeys` (those become rows), and anything that only makes sense in one browser (open panels, the last-used view).

Also mirror the title into the workbook's core properties (`docProps/core.xml` title) so File Explorer and SharePoint show it.

### 4.3 Reading rules

- When a workbook has the `Lanetrace` sheet, its settings replace the browser's settings for that plan.
- When it doesn't, today's behavior applies: browser settings with the import title rules.
- An unknown higher format version opens read-only with a message to update Lanetrace.

## 5. Row identity

Row ID becomes the row key, as `data-format.md` already promises.

- A row with a Row ID is keyed by it.
- A row without one gets the next free integer the first time Lanetrace saves, and Lanetrace writes it into the Row ID column. A toast says how many were filled.
- Duplicate Row IDs: the first keeps it, the rest get new IDs on save, with a toast naming them. Depends On values pointing at a duplicated ID are flagged (they already are when an ID matches no row).
- Workbooks with no Row ID column get one inserted as the first column on first save. Lanetrace asks first, since it changes the sheet's layout.
- `rowKeyFor` (the Title and Swimlane hash) stays only for reading old state files during migration (see 9).

## 6. Keeping Excel and Lanetrace in step

### 6.1 Watching the file

- Keep the `FileSystemFileHandle` in IndexedDB, the same way the sync folder handle is kept today.
- Watch it with `FileSystemObserver` (Chrome and Edge 133 or later). Excel doesn't modify the file in place: it saves a new file and swaps it in. The observer reports `disappeared` (sometimes followed by `errored`) and then stops watching. So on `disappeared`, `errored` or `modified`: disconnect, re-read the file through the same handle (the handle follows the path and returns Excel's new version), and observe it again after about 300 ms. Tested across two Excel saves in a row (14).
- Where `FileSystemObserver` is missing, check `getFile().lastModified` when the tab gains focus and every 5 seconds while it's visible.
- Ignore change events caused by Lanetrace's own save: compare the file's `lastModified` and size to the values recorded right after writing.

### 6.2 Merging

Lanetrace keeps a **base**: the row values as of its last read or write, stored as a per-row hash in the `Lanetrace` sheet (column E) and as full values in memory.

When the file changes on disk:

1. Read the new rows (**theirs**). Lanetrace's current rows, including edits not yet saved, are **mine**.
2. Match rows by Row ID.
3. For each row and field:
   - Same in theirs and mine: nothing to do.
   - Changed only in theirs: take theirs.
   - Changed only in mine: keep mine.
   - Changed in both, to the same value: nothing to do.
   - Changed in both, to different values: a **conflict**.
4. Rows only in theirs are new rows from Excel. Rows in base but missing from theirs were deleted in Excel, unless mine changed them; that's a conflict too.
5. With no conflicts, apply the merge, redraw, and save if mine had unsaved changes.
6. With conflicts, show one dialog listing each row and field, Excel's value and Lanetrace's value, with "Keep Excel's", "Keep mine" and "Keep all mine" buttons. Nothing saves until it's resolved.

This is a three-way merge keyed by Row ID, not a CRDT. A plan has rules (an end date is required, Depends On must point at real rows), and a per-field merge keeps those rules checkable after every merge.

### 6.3 Writing

- Write with `createWritable()` on the workbook's handle. It writes a temporary file and swaps it in, so a crash mid-save can't leave a half-written workbook.
- While Excel desktop has the workbook open, Lanetrace can still read it (Edge read Excel's saved version while Excel held it open), but can't write it or swap a new copy in until Excel closes it (tested, see 14). Expect this to be the normal case, not an edge case: people keep the workbook open in Excel.
- If the write fails because Excel or OneDrive holds the file, keep the bytes (as `PENDING_CACHE` does today), show the waiting state, and retry on the next change, on focus, and every 10 seconds. In Edge 156 a write while Excel holds the file fails with `InvalidStateError`, not `NoModificationAllowedError` (tested, see 14). Treat any `DOMException` from `createWritable`, `write` or `close` as "file busy, retry", except `NotAllowedError`, which means the edit permission is gone (8).
- Before overwriting, compare `lastModified` to the base. If the file changed since the last read, merge first (6.2), then write.

## 7. Writing the workbook without breaking it

### 7.1 Patch, don't regenerate

`exportExcel` builds a fresh template workbook with `generateXlsxTemplate`. Saving that over a user's workbook would throw away their formatting, extra sheets, formulas, comments and column widths. The save path must patch instead:

Edit every XML part with `DOMParser` and `XMLSerializer`, never with string replacement. In testing, a string-built `<sheet ... r:id=...>` made a workbook Excel refused to open, because that workbook declared the `r:` namespace on each element instead of on the root. Parsing first keeps namespaces right whatever tool wrote the file.

- Unzip the current file (the existing `unzip`).
- Replace only `xl/worksheets/sheetN.xml` for `TimelineExcel`, writing cell values into the existing rows and columns and keeping each cell's style index (`s=`).
- Add or replace the `Lanetrace` sheet, its relationship in `xl/_rels/workbook.xml.rels`, its entry in `xl/workbook.xml` and `[Content_Types].xml`.
- Write strings inline (`t="inlineStr"`) so `sharedStrings.xml` stays untouched.
- Leave every other part byte for byte.
- Zip and write.

### 7.2 Cells Lanetrace never touches

Formulas in the `TimelineExcel` sheet stay as formulas: if a cell has `<f>`, Lanetrace reads its cached value and doesn't overwrite it. Editing such a field in Lanetrace shows "This cell is a formula in Excel" and blocks the edit.

A formula that depends on a cell Lanetrace changed keeps its old cached value in the file until Excel recalculates. Excel desktop recalculated on open in testing, so Lanetrace's reads may show the old value only until the next Excel save. Lanetrace shouldn't try to calculate formulas itself.

### 7.3 Fallback save

Without file write access, Save downloads the patched workbook under the same name. The user replaces their file. The result is still one file with everything inside.

## 8. Permissions and the browser

- File access needs a user gesture, so Open or Drop starts it. Drag and drop uses `DataTransferItem.getAsFileSystemHandle()`.
- A picked or dropped file starts with **read** access only (`queryPermission({mode:'readwrite'})` returns `prompt`). The first save must call `requestPermission({mode:'readwrite'})` from a click, which shows Edge's prompt. On a `file://` page in Edge 156 it reads "Save changes to working-copy.xlsx?" and "file:/// will be able to edit working-copy.xlsx", with a "Save changes" button. Since Edge words it as saving, Lanetrace's own button should say "Save to this workbook" rather than talk about permissions. Put that on the first Save click, never on an automatic save.
- After a page reload, reopening the same file through the picker came back `granted` with no second prompt, in the same browser profile (tested, see 14). Lanetrace should still check `queryPermission` before every save and fall back to asking on the next click.
- Every API this needs exists in Edge 156 on both `http://localhost` and a `file://` page: `showOpenFilePicker`, `getAsFileSystemHandle`, `createWritable`, `queryPermission` and `FileSystemObserver` (tested, see 14).
- Managed browsers can block it by policy: [DefaultFileSystemWriteGuardSetting](https://learn.microsoft.com/deployedge/microsoft-edge-policies/defaultfilesystemwriteguardsetting) set to 2 blocks write access for every site, [FileSystemWriteBlockedForUrls](https://learn.microsoft.com/deployedge/microsoft-edge-policies/filesystemwriteblockedforurls) blocks it for listed sites, and the matching read policies (`DefaultFileSystemReadGuardSetting`, `FileSystemReadBlockedForUrls`) block opening. Lanetrace detects a blocked or denied request and falls back to 7.3. Windows Controlled Folder Access can also block writes to protected folders such as Documents ([Microsoft Q&A](https://learn.microsoft.com/answers/a/12307253)); the error message should say so.
- Inside a sandboxed frame (the case `sandboxBlocked()` already handles, such as a SharePoint or Teams viewer), file access isn't available. Opening works read-only and Save is hidden, as downloads are today.
- Nothing leaves the computer. There are no new network calls.

## 9. Moving from linked folders

- When a linked folder has `program-timeline.state.json` and `program-timeline.data.xlsx`, Lanetrace offers "Save as one workbook". It merges the overlay into rows (matching overlay keys with `rowKeyFor` one last time), writes the settings into the `Lanetrace` sheet, saves to a file the user names, and opens that file live.
- The folder files stay where they are until the user deletes them. Lanetrace stops writing to them once the plan is live in a workbook.
- Sync folders remain supported for plans that aren't moved.

## 10. Interface changes

- Settings > Data & sync gains Open plan, the live file's name and state (Live, Waiting for Excel, Read-only, Reconnect), and Save as one workbook.
- The header shows the file name next to the date range, with a small status dot.
- Export Excel stays as a separate action that downloads a clean copy.
- The user guide (press ?) gets an "Open and save a plan" section, replacing most of the sync-folder text.

## 11. Tests

Automated (Playwright, like the existing scripts):

1. Round trip: open the sample workbook, change 3 fields, save; reopen in a new profile; the rows and every saved setting match.
2. Preservation: a workbook with custom fonts, fills, column widths, a formula column and an extra sheet keeps all of them, byte for byte outside `TimelineExcel` and the new sheet.
3. Merge: base, then Excel changes row 3's end date while Lanetrace changes row 5's title: both land, no prompt.
4. Conflict: both change row 3's end date: one prompt, and nothing written until it's answered.
5. Rename: change a title in the file; the row keeps its Row ID, order and Shown state.
6. Lock: hold the file open with a write lock; the edit waits, then saves after release.
7. Missing Row IDs and duplicates: filled and fixed on save, with the toasts.
8. Migration: a folder with state and data files becomes one workbook with the same look.

Manual, on the dev tenant or a personal machine only:

9. Excel desktop on Windows: open, edit, save; Lanetrace reloads. Excel keeps the veryHidden sheet.
10. Excel for the web and Excel on Mac: the veryHidden sheet survives a save. Excel for the web passed on 2026-11-06 (14); Mac is still to do.
11. A workbook in a OneDrive-synced folder: Lanetrace sees OneDrive's updates and waits through OneDrive's lock.
12. Edge's edit-permission prompt: grant it once, save, then confirm a save made while Excel has the file open waits and lands after Excel closes. The prompt needs a real click, from a person or from Windows UI Automation; page scripts and Playwright can't grant it. Passed on 2026-11-06 (14).

## 12. Risks

| Risk | Mitigation |
|---|---|
| Patching XML corrupts a workbook Excel then repairs | Test 2 on a corpus of real-world workbooks; write only well-formed parts; keep a copy of the last good bytes in memory and offer "Undo last save" |
| Excel for the web drops veryHidden sheets | Tested 2026-11-06 (test 10a): it kept the sheet very hidden and kept the custom XML part, so the fallback isn't needed there. Excel on Mac is still untested; keep writing the custom XML part (`customXml/item1.xml`) as the backup |
| The file watcher stops after Excel's save swaps the file | Re-observe on `disappeared` or `errored` (6.1), and keep the focus and interval check as a backstop |
| The edit-permission prompt surprises people | Ask on a click with plain wording; remember the grant per file, as the sync folder does |
| OneDrive conflicts create "Intake-Approach-PC-NAME.xlsx" copies | Detect a sibling with that pattern when the folder is visible and warn |
| Work browsers block file access | Fallback save (7.3) still produces one file |
| A user edits the hidden sheet with a macro | Validate the JSON; on failure, use browser settings and warn |

## 13. Phases

1. **4.18.0: one file.** The `Lanetrace` sheet, Row ID keys, patch-on-save, Open and Save, migration. No watching yet: Lanetrace re-reads the file on focus.
2. **4.18.1: live.** `FileSystemObserver`, the three-way merge and the conflict dialog.
3. **Later, if wanted:** a read-only "presenter" mode that opens the workbook and hides editing, for leaders viewing a plan.

## 14. What was tested

Run on 2026-11-05 on Windows 11 with Excel desktop 16.0 and Edge 156, using a copy of `examples/Lanetrace-Template.xlsx` with a bold, filled title cell, a formula in Notes, a 48-wide column and an extra `Budget` sheet with its own formula. Scripts drove Excel through COM and Edge through Playwright. Test files were temporary copies; no real plan was touched.

| Question | Result |
|---|---|
| Does Excel open a workbook patched at the XML level (two cells rewritten as inline strings, a veryHidden sheet added, a custom XML part added)? | **Yes**, once the XML was built correctly. The first attempt failed because of a namespace prefix (7.1) |
| Does the patch keep the user's formatting and extra content? | **Yes.** Bold and fill on the patched cell, column width, the formula in Notes (which recalculated against the new title), the `Budget` sheet and its formula all intact. 7 of 11 package parts were untouched byte for byte |
| Does Excel keep the veryHidden sheet when it saves? | **Yes.** Still `state="veryHidden"`, settings JSON readable, and Excel's own edit saved alongside |
| Does Excel keep a custom XML part when it saves? | **Yes**, and it adds `itemProps1.xml` for it |
| Can another program read the workbook while Excel has it open? | **Only with sharing allowed.** A read that allows other writers succeeded; a read that doesn't failed. Edge read it while Excel held it open |
| Can another program write or replace it while Excel has it open? | **No.** Opening for write and moving a new copy over it both failed until Excel closed the file (tested from PowerShell as a stand-in for the browser's write) |
| Do the browser APIs exist in Edge 156? | **Yes**, on `http://localhost` and on a `file://` page |
| Does `FileSystemObserver` see Excel's saves? | **Yes, as `disappeared`**, and then the watch stops. Re-observing after each one caught a second save too |
| Is a dropped file writable right away? | **No.** It starts with read access; writing needs the edit prompt (8) |

Run on 2026-11-06 (manual test 12, same PC, Edge 156.0.4314.58, Excel desktop 16.0). The test page was a `file://` copy of `file-sync-test.html`. The edit prompt was clicked through Windows UI Automation, as a person would click it. Excel ran as its own instance and only the test workbook was closed.

| Question | Result |
|---|---|
| What does Edge's edit prompt say? | "Save changes to working-copy.xlsx?", "file:/// will be able to edit working-copy.xlsx", button "Save changes" (8) |
| Does the grant take effect right away? | **Yes.** `prompt` before, `granted` after, and the first save worked on attempt 1 |
| Does the watcher see an Excel save while Excel keeps the file open? | **Yes**, within about 1 second, as `disappeared`. The two `modified` records just before it came from the page's own save a moment earlier, so this matches the 2026-11-05 result |
| Can the browser write while Excel holds the file? | **No.** Two attempts 5 seconds apart failed with `InvalidStateError` (6.3) |
| Does the waiting save land after Excel closes? | **Yes**, on the next retry, about 5 seconds after the close |
| Is the grant still there after a reload? | **Yes.** Reopening the same file after F5 came back `granted` with no prompt (8) |
| Does the workbook survive all of that? | **Yes.** The checker passed 8 of 8: veryHidden sheet, marker, settings JSON with the test token, custom XML part, the `Budget` formula, and Excel's own edit |

The test page clears its log on reload, so the saved log only covers the part after the reload. The earlier lines were rebuilt from the test driver's own capture, which records the error name but not the error message.

Run on 2026-11-06 (manual test 10a): Excel for the web on the 3nf7cm dev tenant's OneDrive, in a Chromium browser. The workbook was uploaded unchanged (same SHA-256), edited in two places, saved by Excel for the web, and downloaded.

| Question | Result |
|---|---|
| Does Excel for the web open the patched workbook? | **Yes**, straight into editing, with no repair prompt |
| Can a user see or unhide the `Lanetrace` sheet there? | **No.** Unhide is greyed out because it lists no hidden sheets |
| Does it keep the veryHidden sheet and the settings when it saves? | **Yes.** Still `state="veryHidden"`, settings JSON unchanged, test token present |
| Does it keep the custom XML part? | **Yes**, and like Excel desktop it adds `itemProps1.xml` and a relationship file beside it |
| Do the user's formula and edits survive? | **Yes.** The checker passed 8 of 8, including the `Budget` formula and the `WEB-EDIT` edit |
| What else does it change? | It renames the sheet part (`sheet4.xml`), moves strings to `sharedStrings.xml`, and adds `calcChain.xml`, as Excel desktop does. A date typed as `2026-12-04` is stored as a date serial (46360), not text, so reads must accept both |

Still not tested: a OneDrive-synced folder (test 11), because this PC has no OneDrive sync client signed in. Excel on Mac (test 10b) needs a Mac.

## 15. Open questions

1. Should saving to the user's own workbook be the default, or should Lanetrace ask "Save edits back to this workbook?" the first time? Proposed: ask once per file.
2. Should the Data view column layout live in the workbook (shared) or the browser (personal)? Proposed: browser, since it's a viewing preference.
3. Should the `Lanetrace` sheet keep a short change log (who saved, when) for audit? Proposed: no; Excel's version history covers it.

## 16. Build notes (4.18)

Written 2026-11-18 while building. Each phase lists what changes, the checks it must pass, and the results.

### 16.1 Decisions on the open questions and spec gaps

| Question | Decision | Why |
|---|---|---|
| 15.1 Ask before saving back? | The first Save on a file is a click on **Save to this workbook**, and Edge's own prompt ("Save changes to X?") is the one question. No second dialog | Edge already asks in plain words. Two prompts in a row for one save is noise |
| 15.2 Data view column layout | Browser only. Not written to the `Lanetrace` sheet. `theme` (light, dark, auto) also stays in the browser; the theme pack goes in the workbook | Viewing preferences, per person |
| 15.3 Change log in the sheet | No | Excel's version history covers it |
| 5: Row ID column missing | Ask first, then add **Row ID after the last column**, not as column A | Inserting a column at A shifts every cell reference, formula, filter range and defined name in the sheet. Adding at the end changes nothing the user built |
| 7.1: settings backup part | Find Lanetrace's custom XML part by its namespace (`urn:lanetrace:settings:1`) among `customXml/item*.xml`, never by name | SharePoint libraries put their own `customXml/item1.xml` into workbooks |
| Undo after a save | Edits are folded into the workbook on save, and the undo history is rebased onto the saved rows, so Ctrl+Z still works after an automatic save. Undoing a save-time Row ID fill is not offered | Autosave every second would otherwise wipe undo |
| Which files open live | A workbook with a `TimelineExcel` sheet in the template layout. CSV, Planner and Smartsheet exports import as before and can be saved as a new Lanetrace workbook | Spec non-goal: no in-place editing of other formats |
| Sync folder while a workbook is live | Paused: no reads or writes to `program-timeline.*` while a plan workbook is open. Close plan resumes the folder | Spec 9: Lanetrace stops writing to the folder once the plan is live |

### 16.2 Phase 1 (4.18.0): one file

What changes:
- Row keys: `id_<Row ID>` when a row has a Row ID; the old Title and Swimlane hash only for rows with none. Saved edits keyed by the old hash move to the Row ID key once, on load.
- Shared workbook code: the desktop prototype's patch-on-save (`e2e4b22`, `desktop/src/workbook-patch.js`) moves into `lanetrace.html`, matched by Row ID and made idempotent. It also writes the very hidden `Lanetrace` sheet (marker, format 1, version, saved at, settings JSON in 30,000-character chunks, Row ID and row hash fingerprints), the custom XML backup part, and the core properties title. Formula cells are never written; an edit that would change one is refused before it is saved.
- Row IDs: blank and duplicate Row IDs get the next free integer on save, with a toast naming the duplicates.
- Reading: a workbook with a `Lanetrace` sheet (or only the custom XML part) applies its settings over the browser's. A higher format version opens read-only.
- Open plan (picker or drop), the live file handle kept in IndexedDB, Save to this workbook on the first click, automatic saves about 1 second after each change, retry while Excel or OneDrive holds the file (any `DOMException` except `NotAllowedError`), re-read on focus. The header shows the file name and its state.
- Fallback: without file access, Save downloads the patched workbook under the same name.
- Migration: a linked folder with `program-timeline.state.json` and `program-timeline.data.xlsx` offers **Save as one workbook**.

Checks (automated, Playwright with headless Chromium, `tests/single-workbook/`):
1. Round trip the template: open, edit 3 fields, change settings, save; reopen in a fresh profile; rows and plan settings match.
2. Excel-re-saved copy (shared strings, `calcChain.xml`, a bold filled title cell, a 48-wide column, a formula in Notes, a `Budget` sheet with a formula): every part except the plan sheet, `workbook.xml`, its relationships, content types and core properties is byte for byte the same; the formula stays a formula; Excel opens the result (COM check).
3. Migration: a folder with a state file (overlay keyed by the old hash) and a data workbook becomes one workbook with the edits in the rows and the settings in the sheet.
4. Row IDs: blanks filled, duplicates renumbered, toasts shown.
5. Refused saves: an edit to a formula cell, a higher format version, a write while the file is held (waits, then lands), lost edit permission.
6. No page errors in any test.

Results, 2026-11-18: **59 of 59 checks passed** (`tests/single-workbook/test_phase1.py`, headless Chromium 148 from Playwright, Excel desktop 16.0 through COM). The workbook handle in the tests lives in the browser's private file system (OPFS), where `getFile`, `createWritable`, `queryPermission` and `FileSystemObserver` behave as they do for a picked file. Edge's permission prompt can't be clicked from a test (spec 14), so lost permission and a held file are simulated by replacing `queryPermission`, `requestPermission` and `createWritable` on the handle.

| Check | Result |
|---|---|
| Template round trip | Edits land in the cells; the `Lanetrace` sheet is very hidden with the marker; plan settings saved and personal ones (column widths, theme, edits) not; the custom XML part and the core title written; a reload reopens the workbook from IndexedDB; a fresh profile shows the same title, subtitle, colors, theme pack, density, blackouts and Today |
| Undo after an automatic save | Ctrl+Z reverts the saved edit and saves the revert |
| Excel-re-saved copy | Only the plan sheet, `workbook.xml`, its relationships and content types changed; `sharedStrings.xml`, `styles.xml`, `calcChain.xml` and the `Budget` sheet byte for byte; the Notes formula, bold and fill and the 48-wide column kept; a new row got Row ID 9 |
| Excel desktop opens the result | Yes, no repair. Sheet very hidden (Visible = 2), formulas intact. Excel then saved it again with its own edits, and Lanetrace read its settings back and saved over Excel's version, keeping Excel's `Budget` edit |
| Formula cell | An edit is refused with "is a formula in Excel"; a row delete that would renumber formula rows is refused and the file stays unchanged |
| Migration | A 4.17 folder (state file with an edit keyed by the old hash, a deleted row) loads as before, offers Save as one workbook, and becomes one workbook with the edit in its row, the row gone and the settings in the sheet. The folder files stay; later edits save to the workbook only |
| Row IDs | A repeated ID gets its own key; Depends On pointing at it is flagged; on save the blank is filled, the repeat renumbered (the first keeps its ID) and the toast names them. A workbook with no Row ID column asks, then gets the column after the last one |
| Held file | `InvalidStateError` twice: "Waiting for Excel", edits kept, file unchanged; the save lands on the next try |
| Lost permission | Nothing written; the header shows Save to this workbook; a denied prompt offers Download a copy |
| Newer format | Opens read-only and never writes |
| Excel saved while Lanetrace had an unsaved edit | Focus re-reads the file: Excel's rename and Lanetrace's edit both show |
| Page errors | None in any test |

Not covered here: the real Edge prompt and Excel's real lock (manual test 12 covers both), OneDrive (test 11), Excel on Mac (test 10b).

### 16.3 Phase 2 (4.18.1): live

What changes:
- The file watcher: `FileSystemObserver` on the workbook's handle. Every report (Excel's swap shows as `disappeared`) stops the watch, re-reads the file after 300 ms through the same handle and watches again. Without `FileSystemObserver`, Lanetrace checks every 5 seconds while the tab is visible, and on focus. Lanetrace's own saves are ignored by comparing `lastModified` and size with the values recorded after writing.
- The three-way merge (6.2) replaces 4.18.0's "the file's rows, with Lanetrace's edits on top". Base is the rows as of the last read or write, kept in memory. A cell changed on one side takes that side; the same change on both is fine; different values on both are a conflict. Rows deleted on one side and changed on the other are conflicts too. New rows from Excel are added.
- One dialog lists every conflict (row, field, Excel's value, Lanetrace's value), with a choice per item and **Keep Excel's**, **Keep all mine** and **Keep my choices**. Nothing saves while it is open; the header says "Choose which to keep".
- At startup, edits left unsaved from an earlier visit are checked against the row fingerprints in the `Lanetrace` sheet: a row Excel changed since Lanetrace last saved, where the same field differs, goes to the same dialog.
- Undo steps hold only Lanetrace's own edits, so after a merge they apply to Excel's new rows as they are, and undo never reverts a change made in Excel.

Checks (`tests/single-workbook/test_phase2.py`): an outside save shows within 2 seconds; an Excel-style swap (write a new file, delete the old one, move the new one into place) and a second swap after it are both seen; Lanetrace's own save is not reported; different cells changed on each side both land with no prompt; the same cell changed on both sides gives one prompt and nothing is written until it is answered, for both answers; a rename in Excel keeps the row's Row ID, place, Shown state and Lanetrace's edit; deletes on either side; the 5-second check without the watcher; the startup check; no page errors.

Results, 2026-11-18: **30 of 30 checks passed**, and phase 1's 59 checks still pass on 4.18.1. One bug found and fixed on the way: when a merge took Excel's values for every pending edit, the header stayed on "Waiting for Excel" with nothing left to save.

Not covered: real Excel saves into a real folder while Edge watches (spec 14 tested the observer with Excel by hand, before this code existed), OneDrive's own swaps (test 11), and two people editing at once (a non-goal).
