#!/usr/bin/env python3
"""
DICOM De-identification Tool
Comprehensive tool for removing PHI from DICOM files with cartoon name substitution
"""

import pydicom
import argparse
import os
import glob
import hashlib
import logging
import random
import shutil
import re
from pathlib import Path

# ANSI color codes for terminal output
GREEN = "\033[32m"
RED = "\033[31m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
RESET = "\033[0m"

# Cartoon names for de-identification
CARTOON_NAMES = [
    "DUCK^DAFFY", "MOUSE^MICKEY", "MOUSE^MINNIE", "DUCK^DONALD",
    "BUNNY^BUGS", "PIG^PORKY", "DEVIL^TASMANIAN", "FUDD^ELMER",
    "LEGHORN^FOGHORN", "PEPE^LEPEW", "TWEETY^BIRD", "SYLVESTER^CAT",
    "ROADRUNNER^SPEEDY", "COYOTE^WILE", "BEAR^YOGI", "BOOBOO^BEAR",
    "FLINTSTONE^FRED", "FLINTSTONE^WILMA", "FLINTSTONE^BARNEY", "FLINTSTONE^BETTY",
    "JETSON^GEORGE", "JETSON^JANE", "JETSON^JUDY", "JETSON^ELROY",
    "SIMPSON^HOMER", "SIMPSON^MARGE", "SIMPSON^BART", "SIMPSON^LISA",
    "GRIFFIN^PETER", "GRIFFIN^LOIS", "GRIFFIN^STEWIE", "GRIFFIN^MEG"
];

# Tags to keep (others will be removed unless explicitly specified)
KEEP_TAGS = frozenset([
    (0x0010, 0x0020),  # PatientID - WILL BE PSEUDONYMIZED  
    (0x0012, 0x0061),  # ClinicalTrialSubjectID
    (0x0012, 0x0020),  # ClinicalTrialProtocolID
    (0x0012, 0x0021),  # ClinicalTrialProtocolName
    # (0x0020, 0x0010),  # StudyID - REMOVED
    (0x0020, 0x000d),  # StudyInstanceUID
    (0x0008, 0x0021),  # SeriesDate
    (0x0010, 0x1010),  # PatientAge
    # (0x0010, 0x0040),  # PatientSex - REMOVED
    # (0x0010, 0x1030),  # PatientWeight - REMOVED
    # (0x0010, 0x1020),  # PatientSize - REMOVED
    (0x0008, 0x0032),  # AcquisitionDateTime
    (0x0008, 0x0022),  # AcquisitionDate
    (0x0008, 0x0031),  # AcquisitionTime
    (0x0008, 0x0020),  # StudyDate
    (0x0008, 0x0030),  # StudyTime
    (0x0008, 0x0023),  # ContentDate
    (0x0008, 0x0033),  # ContentTime
    (0x0028, 0x0004),  # PhotometricInterpretation
    (0x0008, 0x2142),  # CineRate
    (0x0008, 0x2140),  # RecommendedDisplayFrameRate
    (0x0018, 0x1065),  # FrameTime
    (0x0018, 0x1088),  # HeartRate
    (0x0018, 0x0012),  # EffectiveDuration
    (0x0028, 0x0010),  # Rows
    (0x0028, 0x0011),  # Columns
    (0x0028, 0x0008),  # NumberOfFrames
    (0x0028, 0x0002),  # SamplesPerPixel
    (0x0028, 0x0100),  # BitsAllocated
    (0x0028, 0x0101),  # BitsStored
    (0x0028, 0x0102),  # HighBit
    (0x0028, 0x0103),  # PixelRepresentation
    (0x0028, 0x0006),  # PlanarConfiguration
    (0x0028, 0x1101),  # RedPaletteColorLookupTableDescriptor
    (0x0028, 0x1201),  # RedPaletteColorLookupTableData
    (0x0028, 0x1102),  # GreenPaletteColorLookupTableDescriptor
    (0x0028, 0x1202),  # GreenPaletteColorLookupTableData
    (0x0028, 0x1103),  # BluePaletteColorLookupTableDescriptor
    (0x0028, 0x1203),  # BluePaletteColorLookupTableData
    (0x0028, 0x1221),  # SegmentedRedPaletteColorLookupTableData
    (0x0028, 0x1222),  # SegmentedGreenPaletteColorLookupTableData
    (0x0028, 0x1223),  # SegmentedBluePaletteColorLookupTableData
    (0x0018, 0x6040),  # SequenceOfUltrasoundRegions
    (0x0002, 0x0010),  # TransferSyntaxUID
    (0x0018, 0x001a),  # StageName
    (0x0018, 0x001b),  # StageNumber
    (0x0018, 0x001c),  # NumberOfStages
    (0x0008, 0x001c),  # ViewName
    (0x0008, 0x001d),  # ViewNumber
    (0x0008, 0x0050),  # AccessionNumber - WILL BE PSEUDONYMIZED
    (0x0008, 0x1030),  # StudyDescription
    (0x0020, 0x000e),  # SeriesInstanceUID
    (0x0020, 0x0011),  # SeriesNumber
    (0x0008, 0x0016),  # SOPClassUID
    (0x0008, 0x0018),  # SOPInstanceUID
    (0x0020, 0x0013),  # InstanceNumber
    (0x0008, 0x0080),  # InstitutionName
    (0x0008, 0x0070),  # Manufacturer
    (0x0008, 0x1090),  # ManufacturerModelName
    (0x0008, 0x0090),  # ReferringPhysician
    (0x0008, 0x1060),  # ReadingPhysician
    (0x0040, 0xa730),  # ContentSequence
]);

# Tags containing PHI that need pseudonymization
PHI_TAGS = frozenset([
    (0x0010, 0x0010),  # PatientName
    (0x0010, 0x0020),  # PatientID  
    (0x0008, 0x0050),  # AccessionNumber
    (0x0010, 0x0030),  # PatientBirthDate
    (0x0008, 0x0090),  # ReferringPhysician  
    (0x0008, 0x1060),  # ReadingPhysician
    (0x0008, 0x1070),  # OperatorsName
    (0x0008, 0x1080),  # AdmittingDiagnosesDescription
    (0x0010, 0x1000),  # OtherPatientIDs
    (0x0010, 0x1001),  # OtherPatientNames
    (0x0010, 0x2160),  # EthnicGroup
    (0x0010, 0x4000),  # PatientComments
]);


def setup_logging( verbose=False ):
    """Configure logging for the application"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig( 
        level=level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    );


def find_dicom_files( pattern, recursive=False ):
    """Find DICOM files matching the pattern"""
    files = [];
    if recursive:
        # Use ** for recursive globbing
        if not pattern.endswith( '**' ):
            pattern = os.path.join( pattern, '**', '*.dcm' );
        files = glob.glob( pattern, recursive=True );
    else:
        files = glob.glob( pattern );
    
    # Filter to ensure we only process .dcm files
    dicom_files = [f for f in files if f.lower().endswith( '.dcm' )];
    logging.info( f"Found {len( dicom_files )} DICOM files" );
    return dicom_files;


def generate_cartoon_name():
    """Generate a random cartoon name"""
    return random.choice( CARTOON_NAMES );


def hash_accession_number( accession ):
    """Create SHA-256 hash of accession number, truncated to fit field"""
    if not accession:
        return accession;
    
    # Create SHA-256 hash
    hash_obj = hashlib.sha256( str( accession ).encode( 'utf-8' ) );
    hash_hex = hash_obj.hexdigest();
    
    # Truncate to 16 characters (typical AccessionNumber length limit)
    return hash_hex[:16].upper();


def generate_fake_uid():
    """Generate fake UID with pattern 9.9.999.9.{random}.{random}.{random}.{random}.{random}"""
    # Generate 5 random numbers
    randoms = [random.randint( 1000, 9999 ) for _ in range( 5 )];
    return f"9.9.999.9.{randoms[0]}.{randoms[1]}.{randoms[2]}.{randoms[3]}.{randoms[4]}";


def anonymize_date( date_value ):
    """Convert any date to 19700101"""
    if not date_value or str( date_value ).strip() == "":
        return date_value;
    return "19700101";


def anonymize_time( time_value ):
    """Convert any time to 010109"""
    if not time_value or str( time_value ).strip() == "":
        return time_value;
    return "010109";


def anonymize_datetime( datetime_value ):
    """Convert any datetime to 19700101010109"""
    if not datetime_value or str( datetime_value ).strip() == "":
        return datetime_value;
    return "19700101010109";


def dump_dicom_tags( dataset, title="DICOM Tags", changed_tags=None, residual_phi_tags=None ):
    """Dump DICOM tags with color coding"""
    print( f"\n{BLUE}=== {title} ==={RESET}" );
    print( f"{'Tag':<12} {'Name':<35} {'VR':<4} {'Value':<60}" );
    print( "-" * 115 );
    
    changed_tags = changed_tags or set();
    residual_phi_tags = residual_phi_tags or set();
    
    for elem in dataset:
        if elem.VR == 'SQ':  # Skip sequences for now - too complex
            continue;
        if elem.tag.group == 0x7fe0:  # Skip pixel data - too large
            continue;
            
        tag_str = f"({elem.tag.group:04x},{elem.tag.element:04x})";
        name = elem.name or "Unknown";
        vr = elem.VR or "";
        
        # Handle different value types safely
        try:
            if hasattr( elem, 'value' ):
                value = str( elem.value );
                # Truncate very long values
                if len( value ) > 57:
                    value = value[:57] + "...";
            else:
                value = "[No Value]";
        except Exception:
            value = "[Error Reading Value]";
        
        # Color coding
        color = "";
        if elem.tag in changed_tags:
            color = GREEN;
        elif elem.tag in residual_phi_tags:
            color = RED;
            
        print( f"{color}{tag_str:<12} {name:<35} {vr:<4} {value:<60}{RESET}" );


def scan_for_residual_phi( dataset, original_values ):
    """Scan all tags for residual PHI values"""
    residual_phi_tags = set();
    
    # Common PHI patterns
    phi_patterns = [
        r'\b[A-Z][a-z]+\s+[A-Z][a-z]+\b',  # Names like "John Smith"
        r'\b\d{3}-\d{2}-\d{4}\b',           # SSN pattern
        r'\b\d{2}/\d{2}/\d{4}\b',           # Date pattern
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
    ];
    
    for elem in dataset:
        if elem.VR == 'SQ':  # Skip sequences
            continue;
            
        value_str = str( elem.value );
        
        # Check against original values
        for orig_val in original_values:
            if orig_val and orig_val in value_str:
                residual_phi_tags.add( elem.tag );
                logging.warning( f"Found original value '{orig_val}' in tag {elem.tag}" );
                
        # Check against PHI patterns
        for pattern in phi_patterns:
            if re.search( pattern, value_str ):
                residual_phi_tags.add( elem.tag );
                logging.warning( f"Potential PHI pattern found in tag {elem.tag}: {value_str}" );
                
    return residual_phi_tags;


def dump_dicom_comparison( original_dataset, modified_dataset, filepath, changed_tags, residual_phi_tags ):
    """Show before/after comparison of DICOM tags"""
    print( f"\n{CYAN}{'='*120}{RESET}" );
    print( f"{CYAN}BEFORE/AFTER COMPARISON: {os.path.basename( filepath )}{RESET}" );
    print( f"{CYAN}{'='*120}{RESET}" );
    print( f"{'Tag':<12} {'Name':<30} {'VR':<4} {'BEFORE':<35} {'AFTER':<35} {'STATUS':<10}" );
    print( "-" * 120 );
    
    # Get all unique tags from both datasets
    all_tags = set();
    for elem in original_dataset:
        all_tags.add( elem.tag );
    for elem in modified_dataset:
        all_tags.add( elem.tag );
    
    # Sort tags for consistent output
    sorted_tags = sorted( all_tags, key=lambda x: (x.group, x.element) );
    
    for tag in sorted_tags:
        if tag.group == 0x7fe0:  # Skip pixel data
            continue;
            
        tag_str = f"({tag.group:04x},{tag.element:04x})";
        tag_tuple = (tag.group, tag.element);  # Convert BaseTag to tuple for comparison
        
        # Get values from both datasets
        before_value = "[REMOVED]";
        after_value = "[REMOVED]";
        name = "Unknown";
        vr = "";
        status = "";
        color = "";
        
        if tag in original_dataset:
            elem = original_dataset[tag];
            name = elem.name or "Unknown";
            vr = elem.VR or "";
            try:
                before_value = str( elem.value );
                if len( before_value ) > 32:
                    before_value = before_value[:29] + "...";
            except Exception:
                before_value = "[Error]";
        
        if tag in modified_dataset:
            elem = modified_dataset[tag];
            if not name or name == "Unknown":
                name = elem.name or "Unknown";
            if not vr:
                vr = elem.VR or "";
            try:
                after_value = str( elem.value );
                if len( after_value ) > 32:
                    after_value = after_value[:29] + "...";
            except Exception:
                after_value = "[Error]";
        
        # Determine status and color
        if tag_tuple in changed_tags:
            # Check VR to determine color for changed items
            elem_vr = "";
            if tag in original_dataset:
                elem_vr = original_dataset[tag].VR;
            elif tag in modified_dataset:
                elem_vr = modified_dataset[tag].VR;
                
            # UIDs and dates/times should be YELLOW when changed
            if elem_vr in ['UI', 'DA', 'TM', 'DT']:  # UID, Date, Time, DateTime
                status = "CHANGED";
                color = YELLOW;
            else:
                status = "CHANGED";
                color = GREEN;
        elif tag in residual_phi_tags:
            status = "PHI?";
            color = RED;
        elif tag not in modified_dataset and tag in original_dataset:
            status = "REMOVED";
            color = YELLOW;
            after_value = "[REMOVED]";
        elif tag in modified_dataset and tag not in original_dataset:
            status = "ADDED";
            color = MAGENTA;
            before_value = "[NEW]";
        else:
            # Check if values actually changed (for cases where changed_tags might miss some)
            if ( tag in original_dataset and tag in modified_dataset and 
                 before_value != after_value and 
                 before_value != "[Error]" and after_value != "[Error]" ):
                # Check VR to determine color
                elem_vr = original_dataset[tag].VR if tag in original_dataset else "";
                if elem_vr in ['UI', 'DA', 'TM', 'DT']:
                    status = "CHANGED";
                    color = YELLOW;
                else:
                    status = "CHANGED";
                    color = GREEN;
            else:
                status = "KEPT";
                color = "";
        
        print( f"{color}{tag_str:<12} {name:<30} {vr:<4} {before_value:<35} {after_value:<35} {status:<10}{RESET}" );


def deidentify_dicom( filepath, dump=False, verbose=False ):
    """De-identify a single DICOM file"""
    logging.info( f"Processing: {filepath}" );
    
    try:
        # Read DICOM file
        original_dataset = pydicom.dcmread( filepath );
        
        # Create a deep copy for modification
        dataset = pydicom.dcmread( filepath );  # Read again for clean copy
        
        # Store original values for tracking
        original_values = set();
        changed_tags = set();
        
        # Collect original PHI values
        for tag in PHI_TAGS:
            if tag in dataset:
                try:
                    orig_val = str( dataset[tag].value );
                    if orig_val and orig_val.strip():
                        original_values.add( orig_val );
                except Exception:
                    pass;
                    
        # Create backup
        backup_path = filepath.replace( '.dcm', '.DE.dcm' );
        shutil.copy2( filepath, backup_path );
        logging.info( f"Created backup: {backup_path}" );
        
        # Apply de-identification
        
        # 1. Replace PatientName with cartoon name
        if (0x0010, 0x0010) in dataset:
            old_name = str( dataset[0x0010, 0x0010].value );
            new_name = generate_cartoon_name();
            dataset[0x0010, 0x0010].value = new_name;
            changed_tags.add( (0x0010, 0x0010) );
            logging.info( f"Changed PatientName: '{old_name}' -> '{new_name}'" );
            
        # 2. Hash AccessionNumber
        if (0x0008, 0x0050) in dataset:
            old_acc = str( dataset[0x0008, 0x0050].value );
            new_acc = hash_accession_number( old_acc );
            dataset[0x0008, 0x0050].value = new_acc;
            changed_tags.add( (0x0008, 0x0050) );
            logging.info( f"Hashed AccessionNumber: '{old_acc}' -> '{new_acc}'" );
            
        # 3. Pseudonymize PatientID with cartoon name
        if (0x0010, 0x0020) in dataset:
            old_id = str( dataset[0x0010, 0x0020].value );
            new_id = generate_cartoon_name().replace( '^', '_' ) + f"_{random.randint( 1000, 9999 )}";
            dataset[0x0010, 0x0020].value = new_id;
            changed_tags.add( (0x0010, 0x0020) );
            logging.info( f"Changed PatientID: '{old_id}' -> '{new_id}'" );
            
        # 4. Anonymize all UIDs, dates, and times
        uid_count = 0;
        date_count = 0;
        time_count = 0;
        
        for elem in dataset:
            if elem.VR == 'SQ':  # Skip sequences for now
                continue;
                
            # Handle UIDs (VR = UI)
            if elem.VR == 'UI' and elem.value:
                old_uid = str( elem.value );
                new_uid = generate_fake_uid();
                elem.value = new_uid;
                changed_tags.add( (elem.tag.group, elem.tag.element) );  # Convert to tuple
                uid_count += 1;
                if verbose:
                    logging.debug( f"Changed UID ({elem.tag.group:04x},{elem.tag.element:04x}): '{old_uid}' -> '{new_uid}'" );
                    
            # Handle dates (VR = DA)
            elif elem.VR == 'DA' and elem.value:
                old_date = str( elem.value );
                new_date = anonymize_date( old_date );
                if old_date != new_date:
                    elem.value = new_date;
                    changed_tags.add( (elem.tag.group, elem.tag.element) );  # Convert to tuple
                    date_count += 1;
                    if verbose:
                        logging.debug( f"Changed Date ({elem.tag.group:04x},{elem.tag.element:04x}): '{old_date}' -> '{new_date}'" );
                        
            # Handle times (VR = TM)
            elif elem.VR == 'TM' and elem.value:
                old_time = str( elem.value );
                new_time = anonymize_time( old_time );
                if old_time != new_time:
                    elem.value = new_time;
                    changed_tags.add( (elem.tag.group, elem.tag.element) );  # Convert to tuple
                    time_count += 1;
                    if verbose:
                        logging.debug( f"Changed Time ({elem.tag.group:04x},{elem.tag.element:04x}): '{old_time}' -> '{new_time}'" );
                        
            # Handle datetimes (VR = DT)
            elif elem.VR == 'DT' and elem.value:
                old_datetime = str( elem.value );
                new_datetime = anonymize_datetime( old_datetime );
                if old_datetime != new_datetime:
                    elem.value = new_datetime;
                    changed_tags.add( (elem.tag.group, elem.tag.element) );  # Convert to tuple
                    date_count += 1;
                    if verbose:
                        logging.debug( f"Changed DateTime ({elem.tag.group:04x},{elem.tag.element:04x}): '{old_datetime}' -> '{new_datetime}'" );
                        
        logging.info( f"Anonymized {uid_count} UIDs, {date_count} dates, {time_count} times" );
            
        # 5. Remove other PHI tags not in KEEP_TAGS
        phi_tags_to_remove = [];
        for tag_tuple in PHI_TAGS:
            if tag_tuple in dataset and tag_tuple not in KEEP_TAGS:
                phi_tags_to_remove.append( tag_tuple );
        
        for tag_tuple in phi_tags_to_remove:
            if tag_tuple in dataset:
                del dataset[tag_tuple];
                # Tag is a tuple (group, element)
                logging.info( f"Removed PHI tag: ({tag_tuple[0]:04x},{tag_tuple[1]:04x})" );
                
        # 6. Remove other tags not in KEEP_TAGS (but preserve pixel data and file meta)
        tags_to_remove = [];
        for elem in dataset:
            # Convert BaseTag to tuple for comparison with KEEP_TAGS
            tag_tuple = (elem.tag.group, elem.tag.element);
            if ( tag_tuple not in KEEP_TAGS and 
                 elem.tag.group != 0x7fe0 and  # Keep pixel data
                 elem.tag.group != 0x0002 ):   # Keep file meta
                tags_to_remove.append( elem.tag );
                
        removed_count = 0;
        for tag in tags_to_remove:
            if tag in dataset:
                del dataset[tag];
                removed_count += 1;
                if verbose:
                    # elem.tag is a BaseTag object with .group and .element
                    logging.debug( f"Removed tag: ({tag.group:04x},{tag.element:04x})" );
                    
        logging.info( f"Removed {removed_count} non-essential tags" );
                
        # Scan for residual PHI
        residual_phi_tags = scan_for_residual_phi( dataset, original_values );
        
        # Show full comparison dump if requested
        if dump:
            dump_dicom_comparison( original_dataset, dataset, filepath, changed_tags, residual_phi_tags );
            
        # Report residual PHI if not dumping
        if not dump and residual_phi_tags:
            tag_list = [f"({tag.group:04x},{tag.element:04x})" for tag in residual_phi_tags];
            logging.warning( 
                f"There were {len( residual_phi_tags )} tags which may contain PHI: {', '.join( tag_list )}" 
            );
            
        # Write de-identified file
        output_path = filepath.replace( '.dcm', '.DE.DCM' );
        dataset.save_as( output_path );
        logging.info( f"Saved de-identified file: {output_path}" );
        
        return True;
        
    except Exception as e:
        logging.error( f"Error processing {filepath}: {str( e )}" );
        if verbose:
            import traceback;
            logging.error( traceback.format_exc() );
        return False;


def main():
    parser = argparse.ArgumentParser( 
        description='DICOM De-identification Tool',
        epilog='Example: python dicom_deidentifier.py *.dcm --recursive --dump'
    );
    
    parser.add_argument( 
        'pattern', 
        help='File pattern or directory to process (supports wildcards)' 
    );
    parser.add_argument( 
        '--recursive', '-r', 
        action='store_true',
        help='Recursively search directories' 
    );
    parser.add_argument( 
        '--dump', '-d', 
        action='store_true',
        help='Dump DICOM tags before and after processing' 
    );
    parser.add_argument( 
        '--verbose', '-v', 
        action='store_true',
        help='Enable verbose logging' 
    );
    
    args = parser.parse_args();
    
    # Setup logging
    setup_logging( args.verbose );
    
    # Find DICOM files
    dicom_files = find_dicom_files( args.pattern, args.recursive );
    
    if not dicom_files:
        logging.error( "No DICOM files found matching the pattern" );
        return 1;
        
    # Process each file
    success_count = 0;
    for filepath in dicom_files:
        if deidentify_dicom( filepath, args.dump, args.verbose ):
            success_count += 1;
            
    # Summary
    logging.info( f"Processing complete: {success_count}/{len( dicom_files )} files successful" );
    
    if success_count < len( dicom_files ):
        return 1;
    return 0;


if __name__ == '__main__':
    exit( main() );
