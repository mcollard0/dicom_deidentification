# DICOM De-identification Tool 🏥

A comprehensive tool for removing PHI (Protected Health Information) from DICOM medical imaging files while preserving essential clinical data.

## ✨ Features

- **🎭 Cartoon Name Substitution**: Replaces patient names with cartoon characters (Daffy Duck, Mickey Mouse, etc.)
- **🔒 Secure Hashing**: Uses SHA-256 to hash accession numbers while preserving uniqueness
- **🔍 Residual PHI Scanning**: Searches all tags for leftover sensitive information
- **📊 Color-coded Dumps**: Visual tag dumps with color coding for changed/problematic tags
- **🗂️ Recursive Processing**: Process entire directory trees with wildcards
- **💾 Backup Creation**: Creates .DE.dcm backup copies before processing
- **📋 Configurable Tag Lists**: Customizable lists of tags to keep, remove, or pseudonymize

## 🚀 Quick Start

### Basic Usage
```bash
# Process single file
python dicom_deidentifier.py image.dcm

# Process all DICOM files in current directory
python dicom_deidentifier.py *.dcm

# Process recursively with tag dump
python dicom_deidentifier.py *.dcm --recursive --dump
```

### Using the Shortcut
```bash
# Use the batch file wrapper
di *.dcm --dump --recursive
```

## 📝 Command Line Options

| Option | Short | Description |
|--------|-------|-------------|
| `--recursive` | `-r` | Recursively search directories |
| `--dump` | `-d` | Show DICOM tags before/after processing |
| `--verbose` | `-v` | Enable detailed logging |

## 🏷️ Tag Processing

### 🟢 **Tags That Are Kept** (KEEP_TAGS)
- **PatientID** - Pseudonymized with cartoon names + random numbers
- **AccessionNumber** - Hashed with SHA-256 (truncated to 16 chars)
- **Clinical/Technical Tags** - Preserved for medical utility
- **Image Data** - Pixel data always preserved

### 🔴 **Tags With PHI** (PHI_TAGS)
These contain patient information and are either pseudonymized or removed:
- PatientName → Cartoon names (e.g., "DUCK^DAFFY")
- PatientID → Cartoon-based IDs (e.g., "MOUSE_MICKEY_1234")  
- AccessionNumber → SHA-256 hash
- PatientBirthDate → Removed
- Physician Names → Removed

### ⚪ **Other Tags**
All other tags not in KEEP_TAGS are removed to ensure complete de-identification.

## 🎨 Output Examples

### Normal Processing
```
2025-09-25 16:30:15 - INFO - Processing: patient001.dcm
2025-09-25 16:30:15 - INFO - Created backup: patient001.DE.dcm
2025-09-25 16:30:15 - INFO - Changed PatientName: 'Smith^John' -> 'DUCK^DAFFY'
2025-09-25 16:30:15 - INFO - Changed PatientID: 'P12345' -> 'DUCK_DAFFY_7892'
2025-09-25 16:30:15 - INFO - Hashed AccessionNumber: 'ACC001' -> 'A1B2C3D4E5F6G7H8'
2025-09-25 16:30:15 - INFO - Saved de-identified file: patient001.DE.DCM
```

### With --dump Flag (Color-coded)
```
=== ORIGINAL: patient001.dcm ===
Tag          Name                                Value
(0010,0010)  Patient's Name                     Smith^John
(0010,0020)  Patient ID                         P12345
(0008,0050)  Accession Number                   ACC001

=== DE-IDENTIFIED: patient001.dcm ===
Tag          Name                                Value
(0010,0010)  Patient's Name                     DUCK^DAFFY        [GREEN - Changed]
(0010,0020)  Patient ID                         DUCK_DAFFY_7892   [GREEN - Changed]  
(0008,0050)  Accession Number                   A1B2C3D4E5F6G7H8  [GREEN - Changed]
```

## 🔍 Residual PHI Detection

The tool automatically scans for:
- **Original values** appearing in other tags
- **Name patterns** (First Last format)
- **SSN patterns** (XXX-XX-XXXX)
- **Date patterns** (MM/DD/YYYY)
- **Email addresses**

When found, these are flagged in **RED** during --dump mode or reported in the logs.

## 📁 File Naming Convention

| Original | Backup | De-identified |
|----------|---------|---------------|
| `scan.dcm` | `scan.DE.dcm` | `scan.DE.DCM` |

## 🎭 Cartoon Names Used

The tool uses 32 cartoon character names:
- **Disney**: Mickey Mouse, Donald Duck, etc.
- **Looney Tunes**: Bugs Bunny, Daffy Duck, etc.  
- **Hanna-Barbera**: Yogi Bear, Fred Flintstone, etc.
- **Modern Cartoons**: The Simpsons, Family Guy, etc.

## 🛡️ Security Features

- **SHA-256 Hashing**: Cryptographically secure one-way hashing
- **Unique Pseudonyms**: Each file gets different cartoon names
- **Comprehensive Removal**: All non-essential tags removed
- **PHI Pattern Detection**: Regex-based detection of sensitive patterns
- **Backup Preservation**: Original files backed up before modification

## 📋 Requirements

- Python 3.7+
- pydicom library (`pip install pydicom`)

## ⚠️ Important Notes

1. **Backup First**: Always backup your original DICOM files
2. **Test on Sample**: Test on a small dataset first
3. **Review Output**: Use --dump to verify de-identification
4. **Check Logs**: Monitor for residual PHI warnings
5. **Compliance**: Ensure meets your institution's PHI policies

## 🔧 Troubleshooting

### "No DICOM files found"
- Check file extensions are `.dcm`
- Use quotes around wildcards: `"*.dcm"`
- Try `--verbose` for detailed logging

### "Error processing file"
- File may be corrupted or not valid DICOM
- Check file permissions
- Use `--verbose` for error details

## 📄 License & Disclaimer

This tool is for educational and research purposes. Users are responsible for ensuring compliance with applicable privacy regulations (HIPAA, GDPR, etc.) and institutional policies.

---
Created with ❤️ for medical imaging research and privacy protection.
