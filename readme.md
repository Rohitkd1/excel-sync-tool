Create a professional Windows desktop application using Python (preferred: PyQt5 or Tkinter for UI) that can process and synchronize data between multiple Excel files.



Application Requirements



The application should allow the user to:



Upload/select multiple Excel files (.xlsx and .xls)

Select:

Source Excel file

Target Excel file

Source sheet name

Target sheet name

Source column number or column name

Target column number or column name

Read data from the selected sheets and columns.

Automatically identify relationships/matching records between files using:

Exact match

Partial match

Case-insensitive comparison

Trimmed whitespace comparison

Update data from one Excel sheet into another based on matching keys/relations.

Support:

One-to-one mapping

Many-to-one mapping

Duplicate detection

Show preview before updating:

Existing value

New value

Match status

Allow user to confirm before saving changes.

Save updated Excel file as:

New file

Or overwrite existing file

Generate logs/report containing:

Updated rows

Failed matches

Duplicate entries

Timestamp

Technical Requirements

Language: Python

UI Framework: PyQt5 preferred

Excel Processing:

pandas

openpyxl

Architecture:

Modular and scalable

Separate UI, business logic, and Excel processing layers

Error handling for:

Missing sheets

Invalid columns

Corrupted Excel files

Empty rows

Include progress bar for large files.

Support files with more than 100,000 rows efficiently.

Multithreading/background processing to prevent UI freezing.

Advanced Features (Optional but preferred)

Intelligent relation detection between columns

Fuzzy matching using similarity score

Column auto-suggestion

Drag-and-drop Excel upload

Export mapping configuration as JSON

Dark mode UI

Search/filter inside preview table

UI Design



The application should contain:



File upload section

Sheet selection dropdowns

Column selection dropdowns

Mapping configuration panel

Preview grid/table

Logs panel

Start Processing button

Save Output button

Status/progress bar

Expected Output



Generate:



Complete production-ready source code

Folder structure

Requirements.txt

Step-by-step setup instructions

Executable build instructions using PyInstaller

Sample test Excel files

Comments/documentation in code

Additional Requirement



The application should intelligently identify relationships between Excel files even if:



Column names differ slightly

Data contains extra spaces

Text case differs

Some records are partially matching



Use efficient algorithms for matching and updating data.

