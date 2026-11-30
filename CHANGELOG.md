# Changelog

All notable changes to Lanetrace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [4.19.2] - 2026-11-30

Fixes from the first work test of the one-workbook build.

### Fixed
- **Each copy of lanetrace.html keeps its own plan.** Opened as files, every copy shares one browser storage, so a copy in a second folder reopened the first folder's workbook. With the same file name in both folders, the header said Live while showing the other folder's file, and changes made in Excel or by Copilot seemed to vanish. The remembered workbook, settings and unsaved edits are now kept per copy. On its first visit, a copy takes over the settings saved by 4.19.1 and earlier, once

### Changed
- **Open plan is always at the top of the page.** With no plan open, the header shows Open plan. With a plan open, click its file name for Save to this workbook, Open another plan, Download a copy and Close plan
- The sync folder moved into a closed **Older: sync folder** section in Settings > Data & sync. It opens when a folder is linked, offers Close plan to use it while a workbook is open, and no longer says to link the folder beside the HTML

## [4.19.1] - 2026-11-25

Finishes the item form polish, after an accessibility review (WCAG 2.1 AA) and a design review.

### Added
- **Description grows with its text**, from 2 lines up to about 8, then scrolls. Updates grows from 2 to 6 lines. Before, Description showed two lines and cut the third in half
- **Expand description**, the same button Notes has, at the right of the Description label. Only one field is expanded at a time, and Escape shrinks it before it closes the form
- **A fuller Notes toolbar**, matching Prompt Picker: strikethrough, quote, inline code, link and horizontal line join text style, bold, italic and the lists. Bullet, numbered and quote now apply to every selected line
- **Links in Notes.** The link button and Ctrl+K in Notes wrap the selection as a Markdown link and select the address, so a paste fills it in. Ctrl+K anywhere else still opens the command palette. This brings back the link button removed in 4.13.0
- **Notes Preview** (eye icon). It shows the notes formatted, with links that open in a new tab, so links in notes can be clicked at last. Notes stay plain Markdown in the workbook
- Tooltips and Preview draw `~~strikethrough~~`, `> quotes` and `---` lines

### Fixed
- Tab and Shift+Tab stay inside the item form, and the form is announced as modal to screen readers
- Form field borders reach 3:1 contrast in every pack, light and dark (new `--input-border` token). They were 1.27:1
- Toolbar and expand buttons are 32x32 and have accessible names
- The Depends on box no longer shrinks to 26px wide
- The Health dropdown no longer sticks out past the form edge, and the Schedule row wraps to two rows on a phone
- A toast no longer covers Duplicate and Cancel: an earlier toast closes when the form opens, and a toast shown while the form is open sits above its buttons

## [4.19.0] - 2026-11-19

The "Refined tool" restyle, stacked on the one-workbook release.

### Changed
- New look for the app chrome ("Refined tool", see DESIGN.md). The design tokens (type scale, spacing, radius, shadows, derived surface colors) live in one `:root` block with a dark set. The header is sticky and translucent. Buttons, inputs and selects are 32px with 6px corners and a focus ring. View switches are segmented controls. Cards, menus and dialogs have rounded corners and soft elevation. The data grid has 40px rows and a tinted header. Field labels are sentence case.
- The Corporate pack uses zinc neutrals and a charcoal date scale in the app. Exports keep the previous Corporate colors (new `exportLight` pack field), so PNG, SVG and PowerPoint output is unchanged.
- Every theme pack picks up the new look. The new surface tokens are mixed from each pack's own colors.
- The 4.18 additions (plan workbook header state, conflict dialog, live-sync bars) use the same tokens.

## [4.18.1] - 2026-11-18

Live sync with Excel (docs/single-workbook-spec.md, 6 and 16.3).

### Added
- Saves made in Excel show in Lanetrace within a couple of seconds, without loading the file again. A message says how many rows changed. Lanetrace watches the workbook (Edge and Chrome 133 or later) and keeps watching after Excel replaces the file on save. Other browsers check every 5 seconds and when you come back to the tab
- When Excel and Lanetrace changed different cells, both changes keep. When both changed the same cell, or one side deleted a row the other changed, one dialog lists each one with Excel's value and Lanetrace's. Pick per item, Keep Excel's or Keep all mine. Nothing saves until you choose
- Edits left unsaved from your last visit are checked against changes made in Excel since, using the row fingerprints Lanetrace saves in the workbook, and clashes go to the same dialog

### Fixed
- After a merge that took Excel's value for every pending edit, the header no longer stays on Waiting for Excel

## [4.18.0] - 2026-11-18

One workbook (docs/single-workbook-spec.md, 16.2). A folder needs only the plan's workbook, and that is the only file anyone edits: you in Excel, Copilot, or Lanetrace.

### Added
- **Open plan** in Settings > Data & sync, or drop a workbook on the page, in Edge or Chrome. The workbook stays linked and reopens on the next visit. The header shows its name and state: Live, Not saved yet, Waiting for Excel, Read-only or Reconnect
- Edits save back into the workbook about a second after you stop. The first save is a click on **Save to this workbook**, which shows the browser's own permission prompt. Ctrl+S saves now
- Only the plan's cells change. Formatting, other sheets, formulas, column widths and shared strings stay byte for byte. New rows take the last row's formatting. Before writing, Lanetrace reads the new file back and stops if anything differs from what it shows
- The timeline's look saves inside the workbook, on a very hidden sheet named Lanetrace, with a custom XML copy as a backup: title, subtitle, theme pack, density, layout, label and milestone settings, Today, blackouts and swimlane colors, order and visibility. Opening the workbook anywhere gives the same timeline. The title also goes into the file's properties. The Data view's column layout and light or dark mode stay per browser
- While Excel or OneDrive holds the workbook, edits wait in Lanetrace and save once it is free (retried every 10 seconds, on focus and on the next change)
- A cell that is a formula in Excel can't be edited in Lanetrace, and a delete or move that would renumber rows holding formulas, merged cells, links or comments is refused with a reason. **Download a copy** saves the workbook as a download instead
- A workbook saved by a newer Lanetrace opens read-only
- Other columns in the plan sheet load as Data view columns, so their values survive a save
- **Save as one workbook** for a plan from a sync folder, a CSV, Planner or Smartsheet. A linked sync folder with `program-timeline.state.json` and `program-timeline.data.xlsx` offers it in a bar. The folder files stay where they are, and Lanetrace stops writing to them
- Without file access (Firefox, Safari, a work policy that blocks it), Save as one workbook downloads the workbook under the same name
- The user guide (press ?) has an Open and save a plan section

### Changed
- Rows are matched by Row ID, as the data format always said. Renaming an item in Excel keeps its edits and place. Edits saved under the old title-and-swimlane keys move over on load. Rows without a Row ID still match by title and swimlane
- On save, blank Row IDs get the next free number and repeated ones are renumbered (the first keeps it), with a message naming them. A workbook with no Row ID column asks first, then gets one after the last column
- Depends On pointing at a Row ID that more than one row uses is flagged
- The sync folder pauses while a plan workbook is open. Close plan brings it back
- Settings > Data & sync starts with the Plan workbook section, and Load file opens the same picker as Open plan

## [4.17.4] - 2026-11-06

From the first test at work (Edge, OneDrive and a SharePoint site, 2026-11-06).

### Fixed
- Milestone Row no longer leaves blank rows in the strip above the timescale. Setting an item to Row 6 drew rows 1 to 5 even when they were empty, which pushed the chart down by five rows. Empty rows are now skipped, so the item sits one row above the highest row in use. Items keep their order: a higher row number still sits higher.

### Added
- When Lanetrace is opened as a file from one folder but linked to another sync folder, a bar says so: "This page is in X, but Lanetrace loads and saves your plan in the linked folder Y." **Link this folder** opens the folder picker, and **Keep Y** hides the bar for that page and folder. Seen at work: a copy of the folder opened the earlier folder's plan and settings, so the new copy's state file never loaded and edits saved to the old folder. The browser doesn't give a linked folder's full path, so the check compares folder names.

### Changed
- SharePoint and OneDrive web preview (Limited mode): with no plan loaded, the banner now says the chart is Lanetrace's built-in sample, not your plan, and how to open the plan (from File Explorer, or ⋯ → Download). The preview can't read the plan saved next to the HTML, and the sample looked like an error or like someone else's plan.

## [4.17.3] - 2026-11-05

### Fixed
- Compact rows: a title drawn beside its bar could run into the next bar on the same line. The row packer and the renderer now use the same test for whether a title fits inside a bar. Seen at a 1800 px timeline width in the sample (End-user training) and in a Platform lane.
- Fit window now fits. It sized the chart to the card's outer width, so it always scrolled sideways a little, and titles set to Right widened the canvas past the window (270 px on a plan with Right labels on every task). Auto had the same Right-label problem. Both now shrink the time axis until those titles fit, and Timeline width means the whole chart's width.
- Compact rows: items now stack in date order. An item whose title flipped to the left of its bar used to land above earlier items.

## [4.17.2] - 2026-11-05

### Added
- In a swimlane that has sub-swimlanes, items with no sub-swimlane show under a muted **General** label instead of a blank band

### Changed
- The in-app user guide (press ?) is rewritten for the current app: imports, the Data view column menu and Show or hide columns, holiday and blackout bands, the slide PNG and other exports, the sync folder and Reconnect, and current shortcuts. It had listed Start date and Item Type as required; End date is the required date
- The built-in sample is now a 14-month EHR go-live at a fictional community hospital: 25 items across Program Leadership, Clinical Applications, Revenue Cycle, Technical, and Training and Readiness. It follows the phases of a typical EHR rollout and includes an At Risk build with an update, dependencies, a go/no-go decision and one hidden phase 2 item. Edits made to the old sample don't carry over to the new rows
- The Timeline section of Settings mentions blackouts in its summary line
- README screenshots show the new sample and the 4.17 features: the Data view column menu, Show or hide columns, and a change freeze band

## [4.17.1] - 2026-11-04

### Added
- **Download PNG (16:9 slide)** fits the chart, title and legend into a 3840 by 2160 image for a PowerPoint slide. When the chart is so wide that its text gets small, the message says to narrow Timeline width or the date range
- PNG exports show the timeline title, subtitle and a swimlane legend above the chart. With no title, subtitle or legend, the PNG is the chart alone
- Holidays and blackouts in Settings > Timeline: one range per line, such as `2026-11-23 to 2026-11-27 Thanksgiving`. Each range shades the timeline and shows its label under the timescale
- The Today line date also sits next to the export buttons, for a plan exported ahead of a meeting

### Changed
- Download PNG is capped at 3840 pixels wide, and the message says the size it saved

### Fixed
- Label Position Right keeps the label on the right near the chart's right edge. The chart and its timescale grow wider to fit it, instead of flipping the label to the left
- Duration labels set to weeks or months use the next smaller unit for short items, such as "5 days" instead of "0.7 wks"
- Swimlanes that pick their own color no longer turn red, which read as an error or Off Track. A lane you colored red keeps it

## [4.17.0] - 2026-11-04

### Added
- Hide Data view columns. Click a column header for Hide this column, Move left, Move right and Reset width. Show or hide columns, next to + Column, lists every column with a checkbox and up and down arrows, like SharePoint's Edit view columns. Hidden columns save with your settings
- Resize Data view columns by dragging the right edge of a header. Double-click the edge to reset that column

### Changed
- The Data & sync help says what opening as a file means: the browser asks for the folder again each session, so click Reconnect. Opened from a web address, Allow on every visit keeps the folder linked
- The Data view keeps your column order and widths. They save with your settings and in the sync folder, instead of resetting on reload
- The reconnect banner and the Load plan from this folder bar center their message and buttons, so they no longer sit at opposite edges of a wide screen

### Fixed
- When Excel or OneDrive has `program-timeline.data.xlsx` open and Lanetrace cannot save it, Lanetrace keeps the copy and saves it after your next change. It used to drop the copy, so the next restore from the folder could load an older plan
- The failed-save message says another program has the file open, instead of the browser's own error text
- Dragging a Data view column header no longer shows "Drop the .xlsx to load" over the page
- Continue with the sample, while the linked folder still needs permission, offers **Load plan from this folder** when a spreadsheet is beside the HTML. That offer stays hidden while the reconnect gate covers the page. It needs Lanetrace opened from a web address: a page opened as a file can't see the files beside it
- A plan loaded before Reconnect is written into the sync folder once permission is granted. Lanetrace no longer says Excel or OneDrive has the file locked when the browser has not allowed writing yet
- Restore sample, while the folder still needs permission, no longer says the saved plan is on screen, and it no longer covers the page with the reconnect gate

## [4.16.1] - 2026-10-31

### Added
- When the linked folder, or the folder next to the HTML, already has `program-timeline.data.xlsx` or a single spreadsheet, Lanetrace offers **Load plan from this folder**. The folder next to the HTML counts only when Lanetrace is opened from a web address

### Fixed
- Reopening Lanetrace when the browser needs permission for the linked folder no longer leaves the built-in sample looking like your plan. A banner says the plan is in that folder and asks you to reconnect. If the browser still allows a read, the saved plan loads before that reconnect
- Saving `program-timeline.data.xlsx` now reports a failure, such as a file OneDrive or Excel has locked. It used to be only a console warning

## [4.16.0] - 2026-10-29

### Added
- Description field: what an item covers, such as scope, deliverables and definition of done. It sits under the title in the item form and the tooltip, has its own Data view column, and loads and exports as a Description column in Excel and CSV. Planner's Description now loads here instead of into Notes
- Updates field, a running status log. Type an update in the item form or in the Data view's Updates cell, and Lanetrace adds it to the top with the date and time, like SharePoint's Append changes. The item form lists earlier updates under the box, the Data view shows the latest one, and the tooltip and status update show the latest entry. Excel and CSV keep the whole log in one Updates cell, newest first, one entry per line starting with the stamp in brackets: [10/29/2026 2:05 PM] Vendor confirmed the SFTP account. A date alone, like [10/28/2026], also reads as a stamp
- Milestones view in the Data view, next to List and By swimlane. It lists milestones, events and decisions by date, hides Start and Bar Style, and calls End "Date"
- Expand button in the Notes toolbar widens the item form and gives Notes most of the window

### Changed
- Data view shows Start and End as MM/DD/YYYY
- The Excel template has Description and Updates columns, after Title and Notes

### Fixed
- Insert row above and Insert row below put the new row next to the selected row. They added it at the end when the selected row came from the loaded file. The row order is saved, and one undo removes the new row
- In the Milestones view, Insert above or below gives the new row the selected milestone's date, so it lands beside it
- A new row with no dates no longer stops the timeline from drawing. With rows packed, the timeline stayed blank until the row had a date

## [4.15.1] - 2026-10-28

### Changed
- An empty timeline is now a place to start. Drop a spreadsheet on the dashed area, or use Load a file, Add item (N) or Load the sample. It lists what Lanetrace reads (Lanetrace template, Excel, CSV, Planner, Smartsheet) and links to the template. The header says "No dates yet" and "No items"
- When items exist but none show, the chart says how many are hidden and why: the filter matches nothing, swimlanes are turned off, or items have Shown set to false. Only the matching buttons appear: Clear the filter, Show all swimlanes, Open the Data view
- Load the sample on the empty screen also brings back sample items you deleted. Restore sample in Settings still keeps them deleted
- Both screens are HTML over the chart, so they never land in an SVG, PNG, PowerPoint or print export. Print leaves them out

### Fixed
- The header count now counts the filter. With filter text it reads "6 of 22 shown", and "0 of 22 shown" when nothing matches. It used to say "9 items shown" while the chart said every item was hidden. When nothing shows, the header shows no date range, instead of dates for items you can't see

## [4.15.0] - 2026-10-28

### Added
- Load Microsoft Planner and Smartsheet exports. Drop the .xlsx from Planner's Export as Excel or Smartsheet's Export to Excel, and Lanetrace maps it onto its own columns. Planner buckets become swimlanes and the plan name becomes the title, unless you typed your own; the next import replaces a title an import set. In a Smartsheet sheet, indented rows become swimlanes and sub-swimlanes, and parent rows act as grouping. Rows with no start date, or a Duration of 0, become milestones, and Smartsheet predecessors become dependencies. Status carries over: Complete sets 100%, Blocked makes Health Off Track, On Hold makes it At Risk, and Canceled rows are hidden. Rows with no dates load hidden in the Data view. Status, Priority, Labels and Goal come in as Data view columns. The load message says what was hidden or dropped
- Match the columns: a spreadsheet or CSV whose headers don't match the template opens a dialog to choose which column holds the title, dates, swimlane and the rest, with a preview of the first rows. Swimlanes can come from a column, from the sheet's indent levels, or be a single lane. Lanetrace remembers the choice for files with the same columns, and Change mapping in the load message reopens the dialog

### Changed
- Data view: a List | By swimlane switch at the left of the toolbar replaces the Group dropdown, which was easy to miss among the filters
- By swimlane groups sub-swimlanes too. Inside each swimlane, rows with no sub-swimlane come first, then each sub-swimlane under its own indented header with a count and + Add item, which fills in both fields. Drag a row onto a sub-swimlane's header or rows to move it there; dropping it on a swimlane's own header clears the sub-swimlane. One undo reverts the move
- By swimlane hides the Swimlane and Sub-swimlane columns, since the headers show them. List shows them again

- SharePoint preview: the Limited mode banner now says edits made there aren't saved. Export, download, print and copy-image buttons say they're blocked in the preview and point to ⋯ → Download, instead of reporting a download that never arrives
- Confirmations (delete item, remove a column, reset settings, remove edits, disconnect the sync folder) and + Column's name box are Lanetrace dialogs instead of the browser's. SharePoint's preview blocks the browser's, so Delete and + Column did nothing there
- Print from the Data view prints the whole table: no toolbar, scroll box or row controls, with long text wrapped and the header repeated on each page

### Fixed
- Milestone labels above the timescale print to PDF once. Each one was in the PDF's text twice, so copying or searching it gave "AArrcchhiitteeccttuurree"
- Data view: Escape now cancels a cell edit. It saved the typed text before. Enter no longer throws an error after saving (SharePoint's viewer showed it as "A script didn't run correctly on this page")
- Excel cells that hold text from a formula, which is how Planner writes its whole export, now read as text. They read as empty before
- A workbook whose first sheet has the template's headers loads even when that sheet isn't named TimelineExcel

## [4.14.0] - 2026-10-20

### Added
- By swimlane view in the Data tab (Group > By swimlane in the toolbar). Rows sit under a header per swimlane, in timeline order, with the swimlane's color and item count. Each header has + Add item, which opens the item form with that swimlane filled in, and + Add swimlane sits at the end. Drag a row by its grip in Quick look onto another swimlane's rows or header to move it there; undo works as usual. Arrow keys follow the grouped order. The choice is saved with your settings
- New swimlane button in the Data toolbar, next to New item. It opens the Add swimlane form, the same one as Settings > Swimlanes > Add
- Health field: On Track, At Risk or Off Track, or blank for Auto. Auto works it out from the dates and % complete: overdue reads Off Track, behind pace reads At Risk, anything else On Track. It has a column in the Data view (with a colored dot), a choice next to % complete in the item form, and a line in the tooltip, marked "(auto)" when worked out. Excel and CSV import and export carry it as a Health column, matched without regard to capitals, and Green, Amber, Yellow and Red map across; other text is kept as typed. An item marked On Track that is overdue shows in Needs attention. In the Status update, items marked At Risk or Off Track get their own list and feed the suggested rating (Off Track makes it Red, At Risk Yellow)

### Fixed
- The Filter box narrows, down to 120 px, before the header wraps onto a second line, so a title of about 27 characters fits on one line at 1440 px. Before, a long title wrapped the header (101 px tall) with the Filter box at its full 220 px
- Data view: clicking into a dropdown cell that holds a value outside its list, then leaving it, no longer clears the value

## [4.13.0] - 2026-10-17

### Added
- CSV import: load a CSV with the template's headers, such as Lanetrace's own CSV export or Excel's CSV UTF-8, from Settings > Data & sync > Load file, the command palette, or by dropping it on the page. Commas, semicolons or tabs. With a sync folder linked, Lanetrace keeps an Excel copy of the loaded CSV
- Column headers match without regard to capitals, in Excel and CSV files
- "Needs attention" list: clicking the chip lists each flagged item with the reason, and clicking an item opens it. The Data view marks flagged rows with ⚠ in the Quick look column, with the reason on hover, and the marks update as you edit
- Duration on bars (Settings > Timeline > Timescale > Duration): adds each task's or phase's length after its title, such as "Integration Testing · 6 wks". Off by default. Auto uses days under 2 weeks, weeks up to 16 weeks, then months; Days, Weeks and Months fix the unit. Calendar days, counting the start and end day
- Timescale rows (Settings > Timeline > Timescale > Rows). Auto, the default, fits the date range: Month · Week up to about 3 months, Year · Quarter · Month up to about 2 years, Year · Quarter beyond that. You can also pick Year · Quarter · Month, Year · Quarter, Year · Month, Quarter · Month, Quarter · Month · Week or Month · Week. Labels shorten (January 2026, Jan, J) or drop out when space runs out. Grid lines follow the lowest row. Pill shows the lowest row
- Timelines longer than about 2 years now fit the default width. The month row kept the chart from shrinking below 2.4 px per day, so a 3-year portfolio scrolled sideways with about 18 months in view
- Settings panel: Expand all (or Collapse all once every section is open) in the header, and Collapse all and Expand all swimlane buttons in the Swimlanes section, next to Reset colors
- Elapsed time: an optional red bar along the bottom of the timescale from the start of the chart to today (Settings > Timeline > Timeline chrome)

### Changed
- A more compact, modern layout:
  - One-line header: title and dates, Timeline/Data, item count, then Filter, Key, Status update, Settings and a ⋯ menu with Help and the theme switch. The "Add a subtitle" hint shows only while hovering the title or editing
  - The legend row is now a Key button that opens the swimlane colors and item shapes. Settings > Timeline chrome > Key button shows or hides it
  - Larger bars and labels: Compact draws 20 px bars with 12 px labels (was 13 px and 10 px); Normal and Spacious grow to match
  - Rows are packed by default, so items share a row when they do not overlap. Saved timelines keep their row layout
  - On phones the header actions wrap, and Status update and Settings show only their icons. The ⋯ menu moves keyboard focus to its first item
  - Auto width fits the window, so the whole date range shows without sideways scrolling, and refits when the window is resized
- Today marker: the badge hangs from the bottom edge of the timescale with a notch at the exact date, in every density and timescale shape. Before, it drifted with density: over the month names in Ultra, inside the month row in Compact, half on and half off in Normal. The line is thin and solid and draws under the items, so it no longer strikes through labels
- Item form: Bar style and Marker shape are button pickers with drawn previews, matching the Data view, instead of text lists. Auto shows the shape the item will get
- Data view Quick look: the open and menu buttons appear when you hover over a row, select it or tab into it; the notes icon always shows. Touch screens always show them. The row menu adds Duplicate and Hide from timeline (Show on timeline for hidden items)
- Notes toolbar: a text style list (Normal, Heading 1, 2, 3) that applies to the current line, then bold, italic, numbered list and bullet list. Headings and numbered lists were missing from the 4.12.0 toolbar. The link button is removed for now, because links in notes could not be clicked anywhere in the app

### Fixed
- Two swimlanes could get the same automatic color, because a swimlane's color came from its name and the default palette listed one purple twice. Automatic colors now skip colors already in use, including ones you picked, and repeat only after all 7 are used. Swimlanes that did not collide keep their color
- Print / PDF cut the timeline off at the right edge, since it printed at full width; it now scales to the page. Printing in dark mode gave a dark page with a white band; printing now always uses light colors, like the image exports, and switches back afterwards. The Timeline/Data switch and the grey page background no longer print
- Milestones pinned to the same Strip Row overlapped until the labels could not be read. The Strip Row is now the lowest row an item uses: when another pinned label already sits there, the item moves up to the next row with room, and with all 6 rows full it keeps its marker and drops the label
- Sync folder: Lanetrace showed a folder link left by an older Timeline Studio build ("timelinev2" in one report). Browsers give every HTML file opened from disk the same storage, and both used the same names. Lanetrace now uses its own names: settings and edits saved under the old name move over once, and the folder link does not carry over, so you choose the folder once
- Sync folder: a linked folder that was moved or deleted stayed listed as linked. It is now unlinked on startup with a message. When the browser needs permission again, the status reads "Last used folder: … · the browser needs your permission again", with Reconnect, Choose a different folder and Disconnect
- A one-time tip after the first file load suggests linking a sync folder
- Text Row IDs such as ENG-004 loaded as "not a number" from Excel. They now stay as typed, as the template allows
- Loading a spreadsheet kept edits made in Lanetrace earlier and reapplied them to any row with the same title and swimlane, silently overriding the new file. Lanetrace now says how many edits would apply and asks whether to keep them or use the file as it is. Ctrl+Z brings them back. Restoring from the sync folder keeps them without asking
- Settings > Timeline > Milestones has three choices: In swimlanes (every milestone, event and decision stays in its swimlane, even with a Strip Row), As set per item (the default: only items with a Strip Row go above) and Above timeline. Before, "In swimlanes" could not bring down items with a Strip Row, so the toggle looked broken. A note under the choices counts items with a Strip Row and offers Clear Strip Rows. Saved timelines keep their look
- In Ultra density the first row started 4px inside the timescale. The space under the timescale is now the same in every density, with room for the Today badge
- Labels set to Above or Below ran past the right edge of the chart when their item sat near it, such as "General Availability · Mar 15" at narrower widths. Centered labels now slide inward at both edges
- Labels set to Left on items at the start of the timeline ran into the swimlane names. They now move to the right of the item when the left has no room
- Data view in dark mode: the selected row was light blue with white text, which was unreadable. It now mixes the theme's accent into the dark background, with at least 4.5:1 text contrast in every theme pack
- Data view: editing a cell showed the old text and the edit box stacked, doubling the row height. The edit box now replaces the text
- Data view: the row menu (⋮ or right-click) opened below the bottom of the window for rows near the bottom, hiding Delete and the other options. It now opens upward when there is no room below and always stays inside the window
- Duplicate gave the copy no Row ID, which broke Depends on references and Excel round trips. Copies now get the next Row ID
- Numbered lists in notes showed as unnumbered items in tooltips and the item card

## [4.12.0] - 2026-10-15

First public release.

### Added
- Dependencies: a Depends on column takes the Row IDs of items that must finish before an item starts. It is in the Excel template, import, export, the Data view and the item form, where a picker adds items by title and each predecessor shows its finish date
- The "needs attention" chip flags an item that starts before a predecessor finishes, a Row ID that matches no item, an item that depends on itself, and loops. Lanetrace never moves dates
- Status update prompt: dependency conflicts go to DATA TO CONFIRM, a new DEPENDENCY RISKS block lists open items waiting on overdue or behind-pace work, and each item lists what it depends on
- Sample data and the template's sample rows include dependencies
- Dependency arrows, off by default. Turn them on with "Dependency arrows" in Settings > Timeline or from the command palette. Arrows run from the end of each predecessor to the start of its successor, go under the items, and leave milestones from the top or bottom so they miss the label. Hovering over or tabbing to an item highlights its whole chain and fades the rest. A conflict draws red and dashed. Items in a collapsed swimlane connect through its summary bar. Exports include the arrows when they are on
- Swimlane labels wrap by default (Wrap, Shrink or Truncate), with adjustable label and sub-swimlane widths
- Swimlanes without sub-swimlanes show a wide horizontal label; with sub-swimlanes the name runs vertically in the tab
- Timescale shapes: Classic, Rounded, and a single-row Pill
- Option to place milestones, events, and decisions in a strip above the timescale
- Today marker follows the system date and moves at midnight; optional custom "as of" date in Settings
- Font picker using system fonts only (applies to the page and all exports)
- Fine-tune sliders for row height, swimlane spacing, and timeline width on top of the density presets, plus a reset-display icon
- Status update dialog: builds a copyable prompt from current dates and progress, and copies the timeline image for email
- Load warnings for missing required columns and for rows skipped because they have no title
- Labels that cross the edge of the progress fill draw in two colors, one for each background
- Unreadable or impossible dates show in the "needs attention" chip with the original value
- Timeline items are keyboard accessible: Tab reaches each item, its tooltip shows on focus, Enter or Space opens the editor, and screen readers announce title, type, dates and % complete
- Closing the item editor returns focus to the item that opened it, including after a save
- Collapsible swimlanes: click a swimlane name (or Tab to it and press Enter) to show it as one summary bar with its date span, item count and duration-weighted % complete. Click the summary bar to expand. "Collapse all" and "Expand all" are in the command palette (Ctrl+K). The chevrons stay out of exports and print
- Row layout "Auto", the new default: one item per row up to 100 items, then Compact. At 2,000 items this cuts the chart from about 56,000 px tall to 11,500 px. Existing saved choices are kept
- Favicon: the lane mark from the design notes
- Swimlane label color: an "Aa" button in Settings > Swimlanes cycles Auto, White and Dark for each swimlane, previews the result on the lane color, and warns below 3:1 contrast. Undo, rename and Reset colors cover it
- Redesigned Excel template:
  - Styled header (blue = required, ink = optional), sized columns, no gridlines, frozen header and title columns, filter buttons, landscape print fit to one page wide
  - Dropdowns for Item Type, Label Position, Milestone Shape, Bar Style, Shown and Title Color; range checks for dates, % Complete and Milestone Row; a hint on every column when a cell is selected
  - Real date and number cells instead of text
  - Sample rows dated from the current month, covering every item type
  - Instructions sheet: quick start, column reference with accepted values and examples, item types, how Lanetrace reads your data, glossary, and load messages with fixes
- Export to Excel and Export to CSV (Settings > Export & share, the Data view toolbar, and the command palette). Exports every item with your edits, hidden items as Shown = No, and custom columns. The Excel file uses the template layout and loads back into Lanetrace unchanged; the CSV is UTF-8 for other tools
- Initial open-source release
- Generic sample program for the built-in demo data
- Documentation for data format, design, and SharePoint compatibility

### Changed
- Flatter interface: 3px corners on every card, button, input, menu and dialog (they were 4 to 14px), and hairline borders instead of soft shadows. Focus rings are unchanged
- Dark mode uses dark scrollbars and dark date pickers
- A completed milestone, event or decision shows a check before its date ("Sign-off · ✓ Sep 30") instead of a small green dot on the marker, which read as a stray mark and relied on color alone
- The Notes toolbar has four buttons: bold, italic, bullet list and link, the formatting the tooltip and template describe. Headings, numbered lists and code still render when typed
- Bar label color follows contrast with the item's color instead of % complete. Every label in every theme pack, light and dark, now reaches 4.5:1
- Each theme pack has fixed bar label colors: white plus the pack's darkest color. Dark mode previously used one light color for both
- Fifteen lane colors in the Nord, Dracula, Solarized, Warm, Catppuccin, Gruvbox and Slate packs shifted 3-12% lighter or darker to reach 4.5:1. Corporate is unchanged
- Bars run through the end of their end date, and a chevron's point lands on that date
- Items with the same start and end date are milestones when Item Type is blank. Set Item Type to Task for a one-day bar
- Item Type matching ignores case and surrounding spaces. Unknown values fall back to inference instead of drawing as milestones
- Excel cells formatted as % (0.5 = 50%) import correctly, and % Complete is capped at 0-100
- Shown accepts No, N, Off and Hidden in any case to hide an item. Anything else, or blank, shows it
- The PowerPoint export library loads on the first PowerPoint export instead of at startup, pinned to 3.12.0 with an integrity check. The app makes no network requests until then. If the library cannot load, the export downloads a PNG and says why
- Settings footer shows the license instead of a contact email
- Editing a cell in the Data view rebuilds only that row, and the hidden timeline redraws once edits pause. At 2,000 rows an edit takes about 50 ms instead of about 1.1 s
- Data view Notes show as one line of plain text, with the full note on hover, so rows keep an even height
- The legend shows on the Timeline tab only
- Swimlane labels pick white or dark text from each theme's own colors, matching bar labels, instead of a fixed dark color
- Label Position and Milestone Shape import in any case ("above", "Flag")
- Status update prompts:
  - The app computes the suggested Red/Yellow/Green rating from a fixed rule and states the reason, instead of asking the model to judge "several items behind pace"
  - Each audience gets its own format: the executive brief asks for exactly five labeled lines, steering committee leads with decisions needed, project team lists owners and next steps
  - New KEY DATES block with the next milestone and next decision, even when they fall outside the look-ahead window
  - "Coming up" includes in-progress work due inside the window, not only work that starts in it
  - "Decisions not yet made" listed only the look-ahead window; it is now "Decisions due through <date>" plus the count of all open decisions
  - New DATA TO CONFIRM block, checked by rule: progress recorded before an item starts, progress far ahead of the schedule, partial progress on single-date items, and open items with no owner. The model turns these into questions for the program manager
  - Asks for a subject line, and writes [Program name] when the timeline title is still the default instead of calling the program "Lanetrace"
- Milestone Row now moves a single milestone, event or decision into the strip above the timescale even when Settings keeps milestones in their swimlanes. "Auto" follows Settings
- Sub-swimlane suggests the sub-swimlanes already used in the chosen swimlane, in the item editor and in the Data view; typing a new one still works
- One item form everywhere. The Data view's slide-out detail panel is gone; its open button, the timeline, the command palette and New item all use the same form, with the same validation (a Phase needs a start date, every item needs an end date)
- The item form is grouped into sections: item (Title first, type, owner, swimlane), Schedule (dates and % complete on one row), Notes, Appearance (folded, with a one-line summary; opens on its own when the item is hidden or its title has low contrast) and More fields (custom Data view columns). Bar Style is now in the form
- Data view: "Add row" is now "New item" and opens the form titled "New item", pre-filled with the swimlane you filtered to. The new row gets the next Row ID and is selected and scrolled into view. Insert above and below still add blank rows for inline editing
- Data view: a Quick look column after Title holds Open item, a notes indicator with a preview on hover, and the row menu. Delete moved into the row menu (and stays on the toolbar and the Delete key) so it is no longer one click away at the far right
- Data view: Bar Style cells stay on one line, so every row has the same height
- Product name from "Timeline Studio" to "Lanetrace"
- Sample swimlanes to generic: Product, Engineering, Operations, Marketing, Customer Success

### Fixed
- Unreadable dates (15/01/2026, TBD) and impossible dates (2026-02-30) no longer blank the whole timeline
- An inferred item type no longer sticks after the dates change, for example a milestone that gains a start date
- Lowercase "true" or "Yes" in the Shown column no longer hides the item on import
- Grid Shown checkbox matches the timeline: blank shows as checked, lowercase "no" as unchecked
- Data format docs named the title column "Title"; the template and parser use "Milestone/Task Title"
- Tab no longer lands on invisible controls inside closed panels and dialogs (38 controls before)
- Help and the Excel template no longer claim drag-to-reposition or right-click on timeline items, which do not exist
- The template downloads as Lanetrace-Template.xlsx instead of TimelineStudio-Template.xlsx
- The template's sample milestones put their date in Start date, so they did not draw. Its instructions also had the date rules reversed, listed bar styles and shapes the app does not have, and called Color Category a name instead of a hex color
- Milestone Shape and Bar Style columns were ignored on import
- Copy to Clipboard crashed with "Cannot read properties of undefined (reading 'write')" where the browser offers no clipboard (previews, non-secure pages, some locked-down browsers). It now downloads the PNG and explains why
- Items imported with dates like 3/31/2026 opened in the item form with empty date boxes, and saving would erase the dates. The form now converts them
- Items added through the item form had no Row ID
- The item editor's "New swimlane" field was never read on Save. Choosing "＋ New swimlane…" in the Swimlane list now shows a name field under it, and Save creates the swimlane and moves the item into it
- Sub-swimlane separator lines no longer cut across the colored swimlane tab
- PNG, clipboard, and PowerPoint exports now write all styles inline, removing black bands and serif text
- Date-only values no longer display one day early in US time zones
- PNG, clipboard, and PowerPoint exports now keep bands, grid lines, and fonts

### Removed
- Prototype sample data, replaced by the generic sample program

## [0.1.0] - 2026-09-24

### Added
- Core timeline rendering engine
- Excel import via drag-drop
- Data grid view with inline editing
- Undo/redo system
- Command palette (Ctrl+K)
- SVG, PDF, PowerPoint exports
- Theme support (light/dark/auto)
- Density options (ultra/compact/normal/spacious)
- Theme packs
- File System Access API sync (Chromium)
- Accessibility improvements
