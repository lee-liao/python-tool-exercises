# Python Exercise Projects

This repository contains Python exercise programs organized by functionality, demonstrating various PDF processing and database schema analysis capabilities.

## 📁 Project Structure

```
D:\MyCode\Python/
├── pdf_tools/              # PDF processing utilities
│   ├── pdf_analyzer.py     # PDF analysis and extraction
│   └── pdf_modifier.py     # PDF manipulation tools
├── pdm_tools/              # PowerDesigner PDM file utilities
│   ├── pdm_reader.py       # PDM file parser and reader
│   └── pdm_mermaid.py      # Mermaid diagram generator
├── resource/               # Test data and output files
│   ├── input_pdfs/         # Sample PDF files for testing
│   ├── output_pdfs/        # Generated PDF outputs
│   └── pdm/                # PDM files and generated diagrams
└── README.md               # This file
```

## 🛠️ PDF Tools

### pdf_analyzer.py
**Purpose:** Analyze PDF files and extract content

**Features:**
- Extract text content from PDF pages
- Extract tables from PDF documents
- Display page dimensions and metadata
- Show character encoding information

**Requirements:**
```bash
pip install pdfplumber
```

**Usage:**
```bash
python pdf_tools/pdf_analyzer.py <path_to_pdf>
```

**Example:**
```bash
python pdf_tools/pdf_analyzer.py resource/input_pdfs/example.pdf
```

### pdf_modifier.py
**Purpose:** Modify and manipulate PDF files

**Features:**
- Merge multiple PDF files into one
- Split PDF into individual pages
- Rotate PDF pages (90°, 180°, 270°)
- Add watermarks to PDFs

**Requirements:**
```bash
pip install PyPDF2
```

**Usage:**
```bash
# Merge PDFs
python -c "from pdf_tools.pdf_modifier import merge_pdfs; merge_pdfs(['file1.pdf', 'file2.pdf'], 'merged.pdf')"

# Split PDF
python -c "from pdf_tools.pdf_modifier import split_pdf; split_pdf('input.pdf', 'output_pdfs/')"
```

## 🗃️ PDM Tools

### pdm_reader.py
**Purpose:** Read and parse PowerDesigner PDM (Physical Data Model) files

**Features:**
- Parse PDM XML structure
- Extract table definitions
- Display column information with data types
- Show primary keys, unique keys, and indexes
- Support for Chinese characters (UTF-8)
- Detect database type (MySQL, Oracle)

**Requirements:**
- Python 3.7+
- No external dependencies (uses standard library only)

**Usage:**
```bash
# Output to console
python pdm_tools/pdm_reader.py <path_to_pdm>

# Save to UTF-8 file
python pdm_tools/pdm_reader.py <path_to_pdm> output.txt
```

**Example:**
```bash
python pdm_tools/pdm_reader.py resource/pdm/工卡编辑器-20231128.pdm output.txt
```

**Output Format:**
```
Database Type: Oracle
Tables: 43
Sequences: 0

============================================================
Table: mro_jccube_jc_base
  Name: 工卡编辑器-工卡基本信息表
  Comment: 工卡编辑器-工卡基本信息表

  Columns:
    - id: VARCHAR2(50) [NOT NULL]
    - jc_number: VARCHAR2(100) [NULL]
    - jc_status: VARCHAR2(20) [NULL]
  Primary Key: pk_mro_jccube_jc_base (id)
```

### pdm_mermaid.py
**Purpose:** Generate Mermaid ER diagrams from PDM files

**Features:**
- Generate Mermaid ER diagram syntax
- Display tables with columns and data types
- Mark primary keys (PK) and foreign keys (FK)
- Infer relationships from column naming conventions
- Handle invalid data types automatically
- Support for large schemas (can limit table count)

**Requirements:**
- Python 3.7+
- No external dependencies (uses standard library only)

**Usage:**
```bash
# Generate diagram for all tables
python pdm_tools/pdm_mermaid.py <path_to_pdm> output.mmd

# Generate diagram for first 20 tables
python pdm_tools/pdm_mermaid.py <path_to_pdm> output.mmd 20
```

**Example:**
```bash
python pdm_tools/pdm_mermaid.py resource/pdm/工卡编辑器-20231128.pdm diagram.mmd
```

**Output Format:**
```mermaid
erDiagram
    mro_jccube_jc_base {
        id VARCHAR2(50) PK
        jc_number VARCHAR2(100)
        jc_status VARCHAR2(20)
    }
    mro_jccube_jc_step {
        id VARCHAR2(50) PK
        jc_id VARCHAR2(50) FK
        step_number VARCHAR2(50)
    }
    mro_jccube_jc_step ||--|{ mro_jccube_jc_base : jc_id
```

## 📊 Resource Files

### PDM Test Data
**File:** `resource/pdm/工卡编辑器-20231128.pdm`
- **Size:** 591KB
- **Database:** Oracle 11g
- **Tables:** 43 tables
- **Content:** 工卡编辑器 MRO system database schema

### Generated Outputs
- **diagram.mmd** - Mermaid ER diagram (19KB)
- **pdm_output.txt** - Plain text schema output (62KB)

### PDF Test Data
- **example.pdf** - Sample PDF for testing (434KB)

## 🔧 Installation

**Required Python version:** 3.7+

**Install dependencies:**
```bash
# PDF tools
pip install pdfplumber PyPDF2

# PDM tools (no external dependencies required)
```

## 📝 Usage Examples

### Complete Workflow: PDM to Mermaid Diagram

```bash
# 1. Read PDM file and save to text
python pdm_tools/pdm_reader.py resource/pdm/工卡编辑器-20231128.pdm schema.txt

# 2. Generate Mermaid diagram
python pdm_tools/pdm_mermaid.py resource/pdm/工卡编辑器-20231128.pdm diagram.mmd

# 3. View diagram online
# Copy diagram.mmd content to: https://mermaid.live/
```

### PDF Analysis Workflow

```bash
# 1. Analyze PDF content
python pdf_tools/pdf_analyzer.py resource/input_pdfs/example.pdf

# 2. Modify PDF (rotate pages)
python -c "from pdf_tools.pdf_modifier import rotate_pages; rotate_pages('input.pdf', 'output.pdf', 90)"
```

## 🎯 Key Features

### PDF Tools
- **Text Extraction:** Extract text from PDF documents
- **Table Extraction:** Parse and display tables in PDFs
- **PDF Manipulation:** Merge, split, rotate PDFs
- **Watermarking:** Add watermarks to PDF pages

### PDM Tools
- **PDM Parsing:** Read PowerDesigner PDM files
- **Schema Analysis:** Extract complete database schema
- **Mermaid Generation:** Create ER diagrams automatically
- **Chinese Support:** Proper UTF-8 encoding for Chinese content
- **Relationship Inference:** Auto-detect foreign key relationships
- **Data Validation:** Handle invalid data types gracefully

## 🐛 Known Issues & Fixes

### Invalid NUMBER Data Types
The PDM file contains invalid `NUMBER(22,127)` data types. The parser automatically fixes these to `NUMBER(22)`.

### Foreign Key Relationships
The PDM file has an empty References section. The tool infers relationships from column naming conventions (e.g., `table_id` → `table.id`).

## 📚 Technical Details

### Mermaid Relationship Syntax
- `||--||` - One-to-one relationship
- `||--o{` - One-to-many (zero or more)
- `||--|{` - One-to-many (one or more)
- `}o--o{` - Many-to-many

### Oracle Data Types
- `VARCHAR2(n)` - Variable-length string
- `NUMBER(p)` - Integer with p digits
- `NUMBER(p,s)` - Fixed-point with p total digits, s decimal places
- `DATE` - Date and time value

## 📄 License

This is a learning exercise project. Based on:
- [pdmreader](https://github.com/bianjp/pdmreader) by bianjp (MIT License)

## 👨‍💻 Author

Python Exercise Projects - Learning and demonstration purposes

---

**Last Updated:** June 16, 2026
