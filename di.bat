@echo off
REM DICOM De-identification Tool Wrapper
REM Usage: di *.dcm --dump --recursive

python "%~dp0dicom_deidentifier.py" %*
