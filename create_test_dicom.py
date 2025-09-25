#!/usr/bin/env python3
"""
Create a test DICOM file for demonstration purposes
"""

import pydicom
from pydicom.dataset import Dataset, FileDataset
from pydicom.uid import ExplicitVRLittleEndian
import tempfile
import os
from datetime import datetime
import numpy as np

def create_test_dicom( filename="test_patient.dcm" ):
    """Create a simple test DICOM file with PHI for demonstration"""
    
    # Create file meta information
    file_meta = Dataset();
    file_meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.2";  # CT Image Storage
    file_meta.MediaStorageSOPInstanceUID = "1.2.3.4.5.6.789";
    file_meta.ImplementationClassUID = "1.2.3.4.5.6.7.8.9.0";
    file_meta.TransferSyntaxUID = ExplicitVRLittleEndian;
    
    # Create the main dataset
    ds = FileDataset( filename, {}, file_meta=file_meta, preamble=b"\0" * 128 );
    
    # Add Patient Information (PHI)
    ds.PatientName = "Smith^John^Middle^Jr";
    ds.PatientID = "P12345678";
    ds.PatientBirthDate = "19800315";
    ds.PatientSex = "M";
    ds.PatientAge = "044Y";
    ds.PatientWeight = "75.5";
    ds.PatientSize = "175.0";
    
    # Add Study Information
    ds.StudyInstanceUID = "1.2.3.4.5.6.7.8.9.10.11";
    ds.StudyID = "STU001";
    ds.StudyDate = "20250925";
    ds.StudyTime = "143022";
    ds.AccessionNumber = "ACC20250925001";
    ds.StudyDescription = "CT CHEST W/O CONTRAST";
    
    # Add Series Information
    ds.SeriesInstanceUID = "1.2.3.4.5.6.7.8.9.10.11.12";
    ds.SeriesNumber = "1";
    ds.SeriesDate = "20250925";
    
    # Add Instance Information
    ds.SOPInstanceUID = "1.2.3.4.5.6.7.8.9.10.11.12.13";
    ds.SOPClassUID = file_meta.MediaStorageSOPClassUID;
    ds.InstanceNumber = "1";
    
    # Add Institution Information
    ds.InstitutionName = "General Hospital";
    ds.ReferringPhysician = "Dr. House^Gregory";
    ds.ReadingPhysician = "Dr. Wilson^James";
    
    # Add Technical Information
    ds.Manufacturer = "ACME Medical";
    ds.ManufacturerModelName = "SuperScan 3000";
    ds.Rows = 512;
    ds.Columns = 512;
    ds.BitsAllocated = 16;
    ds.BitsStored = 12;
    ds.HighBit = 11;
    ds.PixelRepresentation = 0;
    ds.SamplesPerPixel = 1;
    ds.PhotometricInterpretation = "MONOCHROME2";
    
    # Create simple pixel data (gray gradient)
    pixel_array = np.zeros( (512, 512), dtype=np.uint16 );
    for i in range( 512 ):
        pixel_array[i, :] = i * 8;  # Create gradient
        
    ds.PixelData = pixel_array.tobytes();
    
    # Save the file
    ds.save_as( filename );
    print( f"Created test DICOM file: {filename}" );
    print( f"Patient Name: {ds.PatientName}" );
    print( f"Patient ID: {ds.PatientID}" );
    print( f"Accession Number: {ds.AccessionNumber}" );
    
    return filename;

if __name__ == '__main__':
    create_test_dicom();
