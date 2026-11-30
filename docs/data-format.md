# Lanetrace Data Format

This document describes the column schema for Lanetrace timeline data, loaded from Excel or CSV.

## Excel Requirements

- Lanetrace reads the sheet named **TimelineExcel**, as in the template. Without one, it reads Planner's Consolidated Data sheet, or else the first sheet
- Data should be in a table format with headers in the first row. Template header names load directly; capitals do not matter. Lanetrace warns on load when a required column is missing or rows are skipped for having no title
- Download the template from Settings > Download template for a pre-formatted starting point

## CSV

A CSV file with the same headers loads the same way: Lanetrace's own Export to CSV, Excel's CSV UTF-8, or text from another tool. Commas, semicolons or tabs all work; Lanetrace uses whichever the header row has. Quote a value that contains the separator or a line break. Write dates as 2026-03-31 or 3/31/2026.

## Planner, Smartsheet and other exports

A file whose headers don't match the template is mapped onto it on load.

- **Microsoft Planner:** use the plan's Export as Excel. Buckets become swimlanes and the plan name becomes the timeline title. Planner has no % complete, so Completed reads 100%, Not started 0%, and In progress the share of checklist items done, or 50% without a checklist. Checklist items are added to the notes.
- **Smartsheet:** use Export to Excel. Indented rows become swimlanes (the first level under the project row) and sub-swimlanes (the next level). Parent rows act as grouping, unless their children have no dates. A Duration of 0 makes a milestone. Predecessors become Depends on, and links to parent rows are dropped. A Health column with Smartsheet's colored balls maps across, with Blue as Auto.
- **Status, in either:** Complete sets 100%, Blocked makes Health Off Track, On Hold makes it At Risk, and Canceled rows are hidden.
- **Rows with no dates** load hidden, so they are in the Data view but not on the timeline.
- **Status, Priority, Labels and Goal** come in as Data view columns. They are not saved when the page reloads, and Export to Excel writes them as extra columns.
- **Anything else** opens Match the columns: pick which column holds the title, the dates, the swimlane and the rest, with a preview. Lanetrace remembers the choice for files with the same columns, and Change mapping in the load message reopens it.

Microsoft Project exports are not tested.

## Column Reference

### Required Columns

| Column | Internal Name | Type | Description |
|--------|---------------|------|-------------|
| Row ID | RowID | Integer/Text | Unique identifier for each row. Lanetrace matches its edits to rows by Row ID (4.18). Blank or repeated IDs get the next free number when Lanetrace saves the workbook |
| Swimlane | Swimlane | Text | Top-level grouping (e.g., "Engineering", "Product") |
| Milestone/Task Title | Title | Text | Item label displayed on the timeline. The header must read exactly "Milestone/Task Title". |
| End date | EndDate | Date | Required for all items |

### Optional Columns

| Column | Internal Name | Type | Default | Description |
|--------|---------------|------|---------|-------------|
| Sub-swimlane | SubSwimlane | Text | (blank) | Nested grouping within a swimlane |
| Description | Description | Text | (blank) | What the item covers: scope, deliverables, definition of done. Shows under the title in the tooltip and item form |
| Start date | StartDate | Date | (blank) | Blank = milestone (single date) |
| % Complete | PercentComplete | Integer 0-100 | 0 | Progress indicator. Cells formatted as % in Excel (0.5 = 50%) are converted when every value in the column is 0-1. Values outside 0-100 are capped. |
| Owner | TaskOwner | Text | (blank) | Person or team responsible |
| Depends on | DependsOn | Text | (blank) | Row IDs of items that must finish before this one starts, separated by commas, semicolons or spaces (e.g., `3, 5`). Finish-to-start only. Lanetrace flags an item that starts before a predecessor finishes (the same day is fine), IDs that match no row, self-references and loops. It never moves dates. |
| Notes | Notes | Text | (blank) | Free text, supports Markdown |
| Updates | Updates | Text | (blank) | Running status log, newest first. Each entry starts with its date and time in brackets, one per line: `[10/29/2026 2:05 PM] Vendor confirmed the SFTP account`. A date alone, like `[10/28/2026]`, also counts as a stamp. Lanetrace adds new entries with the date and time; text without stamps reads as one entry |
| Item Type | ItemType | Text | Auto | Task/Phase/Milestone/Event/Decision |
| Label Position | LabelPosition | Text | Auto | Auto/Above/Below/Left/Right/Inside (any case) |
| Milestone Shape | MilestoneShape | Text | (type default) | diamond, diamond-tall, circle, triangle-right, triangle-down, triangle-down-large, star, flag (any case) |
| Bar Style | BarStyle | Text | Auto | Flat/Chevron/Pill. Auto gives tasks a chevron and phases rounded ends |
| Milestone Row | MilestoneTier | Integer 1-6 | (blank) | Moves a milestone, event or decision into that row of the strip above the timescale. If another pinned label already uses that row, the item moves up to the next row with room. Rows nobody uses are skipped (4.17.4), so Row 6 with rows 1 to 5 empty sits right above the rows in use; a higher number still sits higher. Settings > Timeline > Milestones decides how it applies: In swimlanes ignores it, As set per item (the default) uses it, Above timeline moves every milestone up and uses it to pick the row |
| Shown | IsShown | Boolean | TRUE | FALSE, No, N, 0, Off or Hidden (any case) hides the item. Anything else, or blank, shows it. |
| Color Category | ColorCategory | Text | (blank) | Hex color override (e.g., #78BE20) |
| Title Color | TitleColor | Text | Auto | Auto/White/Dark or a hex color for the item label |
| Health | Health | Text | Auto | On Track/At Risk/Off Track (any case; Green, Amber, Yellow and Red also map). Blank is Auto: Lanetrace works it out from the dates and % complete (overdue = Off Track, behind pace = At Risk, otherwise On Track; complete items have none). Other text is kept as typed. An item marked On Track that is overdue shows in Needs attention, and At Risk or Off Track feeds the Status update rating |

## Item Type Inference

If ItemType is blank, Lanetrace infers the type:

| Condition | Inferred Type |
|-----------|---------------|
| StartDate blank, EndDate present | Milestone |
| StartDate and EndDate on the same day | Milestone |
| Duration of 92 days or less | Task |
| Duration over 92 days | Phase |

Explicit ItemType values override inference:
- `Task`
- `Phase`
- `Milestone`
- `Event`
- `Decision`

Matching ignores case and surrounding spaces (`task ` works). Unrecognized values fall back to inference.

For a one-day task drawn as a bar (a workshop or cutover day), set Item Type to `Task`. Otherwise a row with the same start and end date becomes a milestone.

Bars include their end date: a task from 2026-03-01 to 2026-03-31 runs through the end of March 31.

## Date Formats

Lanetrace accepts dates in these formats:
- ISO 8601: `2026-01-15`
- US format: `1/15/2026` or `01/15/2026`
- Excel serial numbers (handled automatically)

Unreadable or impossible dates (`15/01/2026`, `2026-02-30`, `TBD`) are not drawn. They show in the "needs attention" chip with the original value.

## Markdown in Notes

The Notes field supports basic Markdown:

```markdown
**bold** and *italic*

- Bullet list
- Another item

1. Numbered list
2. Second item

`inline code`

~~strikethrough~~

> A quote

[Link text](https://example.com)

---
```

The Notes toolbar in the item form writes all of these. Ctrl+K in Notes adds a link. The Preview button (eye icon) shows the notes formatted, with links you can click. Notes are stored as plain Markdown text, so Excel and Copilot edits keep working.

## Character Limits

| Field | Max Characters |
|-------|----------------|
| Timeline title | 50 |
| Subtitle | 80 |
| Swimlane name | 30 |
| Sub-swimlane | 30 |
| Item title | 100 |
| Description | Unlimited |
| Updates | Unlimited |
| Notes | Unlimited |

## Row ID Best Practices

Lanetrace matches rows by Row ID (4.18). Renaming an item, moving it to another swimlane or editing its dates in Excel keeps its place and any edits Lanetrace has not saved yet.

- Use stable, unique identifiers
- Don't change Row IDs once a plan is in use
- Recommended: sequential integers (1, 2, 3, ...)
- Alternative: meaningful codes (PROD-001, ENG-002)

When Lanetrace saves into a workbook:

- A row with no Row ID gets the next free number
- A repeated Row ID: the first row keeps it, the others get new numbers, and a message names them. Depends On values that point at a repeated ID are flagged before the save
- A workbook with no Row ID column: Lanetrace asks, then adds the column after the last column, so no formula or range in the sheet shifts

Rows with no Row ID are matched by title and swimlane until they get one. Edits saved by Lanetrace 4.17 or earlier (browser storage, `program-timeline.state.json`) were keyed that way and move to Row ID keys on load.

## Saving Into Your Workbook (4.18)

In Edge and Chrome, a workbook opened with Open plan, or dropped on the page, is the plan. Lanetrace writes edits back into it:

- Only the cells on the **TimelineExcel** sheet change, in the same rows and columns. Each cell keeps its formatting. Text is written as inline text, so `sharedStrings.xml` stays as it is
- Other sheets, styles, column widths, filters, comments and images are copied unchanged
- **Formulas:** a cell that holds a formula is never written. Lanetrace reads its last calculated value, and an edit to it is refused ("is a formula in Excel"). Deleting or moving rows is refused when the plan rows hold formulas, merged cells, links or comments, since row numbers would change; edits and new rows at the end still save
- **Other columns:** headers that aren't Lanetrace columns load as Data view columns, so their values survive a save
- New rows go under the last plan row with the last row's formatting
- An Excel table (ListObject) on the sheet grows with new rows; Lanetrace can't add a new column to a table

### The Lanetrace sheet

Settings that belong to the plan save inside the workbook on a sheet named **Lanetrace**, set to very hidden: Excel's Unhide menu doesn't list it. Excel desktop and Excel for the web keep it when they save. Lanetrace finds it by name, so it doesn't matter that Excel renames the sheet's part or moves its text into shared strings.

| Cell | Holds |
|---|---|
| A1 | `lanetrace-workbook` (marker) |
| B1 | Format version (`1`). A workbook with a higher number opens read-only |
| A2 | Lanetrace version that last saved |
| A3 | Saved at (ISO time) |
| A5 down | Settings JSON, in chunks of 30,000 characters |
| D5 down, E5 down | Row ID and a hash of that row's values when Lanetrace last saved. Used to spot rows changed in Excel |

Saved here: title, subtitle, theme pack, density and layout, label and milestone settings, Today, holidays and blackouts, legend and grid options, and swimlane colors, order, hidden and collapsed swimlanes. Not saved here: the Data view's column order, widths and hidden columns, light or dark mode, and edits (those go into the rows).

A copy of the same settings is in a custom XML part (`customXml/itemN.xml`, namespace `urn:lanetrace:settings:1`) as a backup, and the title also goes into the workbook's properties, so File Explorer and SharePoint show it.

Don't edit the Lanetrace sheet. If its JSON can't be read, Lanetrace uses the backup part, then this browser's settings, and says so.

## Example Data

```
Row ID | Swimlane    | Milestone/Task Title | Start date | End date   | Item Type
-------|-------------|----------------------|------------|------------|----------
1      | Product     | Discovery Phase      | 2026-07-01 | 2026-09-30 | Phase
2      | Engineering | API Development      | 2026-09-15 | 2026-12-31 | Phase
3      | Product     | Requirements Sign-off|            | 2026-09-30 | Milestone
4      | Engineering | Architecture Review  |            | 2026-09-15 | Decision
5      | Marketing   | Launch Announcement  |            | 2027-03-01 | Event
```
