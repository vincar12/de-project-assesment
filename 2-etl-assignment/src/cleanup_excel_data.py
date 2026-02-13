"""
Excel Data Cleanup Script

Performs the following cleanup operations:
1. Remove duplicate city codes (keeps first occurrence)
2. Fill missing values in Alamat2 and Alamat3 with 'UNKNOWN'
3. Correct capitalization in Alamat4 to match City master data
"""

import pandas as pd
import logging
from pathlib import Path
from datetime import datetime
from typing import Tuple, Dict, List
import re
from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein


class ExcelDataCleanup:
    """Cleans and standardizes Excel data"""
    
    def __init__(self, city_file: str, asset_file: str, log_dir: str = None):
        self.city_file = city_file
        self.asset_file = asset_file
        self.city_df = None
        self.asset_df = None
        self.city_df_original = None
        self.asset_df_original = None
        self.citycode_lookup = {}  # Lookup table for duplicate city codes
        self.city_lookup = {}  # Lookup table for city name mappings
        
        # Setup logging
        if log_dir is None:
            log_dir = Path(self.city_file).parent.parent / 'logs'
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.logger = self._setup_logger()
        
        # Cleanup tracking
        self.cleanup_report = {
            'duplicate_citycode_mappings': 0,
            'missing_values_filled': {},
            'alamat4_corrected': 0,
            'orphaned_records_remaining': 0
        }
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logger for cleanup operations"""
        logger = logging.getLogger('ExcelDataCleanup')
        logger.setLevel(logging.DEBUG)
        logger.handlers = []
        
        # File formatter
        file_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Console formatter
        console_formatter = logging.Formatter('%(message)s')
        
        # File handler
        log_filename = self.log_dir / f'cleanup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
        file_handler = logging.FileHandler(log_filename)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        
        self.log_file = log_filename
        return logger
    
    def load_files(self) -> bool:
        """Load Excel files"""
        try:
            self.logger.info("Loading Excel files...")
            self.city_df = pd.read_excel(self.city_file, sheet_name='Sheet1')
            self.asset_df = pd.read_excel(self.asset_file, sheet_name='Sheet1')
            
            # Keep originals for comparison
            self.city_df_original = self.city_df.copy()
            self.asset_df_original = self.asset_df.copy()
            
            self.logger.info(f"✓ City Indonesia loaded: {len(self.city_df)} rows")
            self.logger.info(f"✓ Assessment Data Asset loaded: {len(self.asset_df)} rows\n")
            return True
        except Exception as e:
            self.logger.error(f"Failed to load files: {str(e)}")
            return False
    
    def remove_duplicate_citycodes(self) -> None:
        """Create lookup table for duplicate city codes instead of removing them"""
        self.logger.info("=" * 80)
        self.logger.info("CLEANUP 1: Creating Lookup Table for Duplicate CityCode Entries")
        self.logger.info("=" * 80)
        
        # Find duplicates
        duplicates = self.city_df[self.city_df.duplicated(subset=['CityCode'], keep=False)]
        
        if len(duplicates) == 0:
            self.logger.info("✓ No duplicate CityCode values found\n")
            self.citycode_lookup = {}
            return
        
        # Group by CityCode to create lookup mapping
        dup_codes = duplicates['CityCode'].unique()
        self.logger.info(f"Found {len(dup_codes)} duplicate CityCode entries:\n")
        
        # Create lookup table mapping duplicates to first occurrence
        self.citycode_lookup = {}
        
        for code in sorted(dup_codes):
            code_entries = self.city_df[self.city_df['CityCode'] == code].reset_index(drop=True)
            
            # Use first occurrence as the official record
            official_city = code_entries.iloc[0]['City']
            self.citycode_lookup[code] = official_city
            
            self.logger.info(f"  CityCode: {code}")
            self.logger.info(f"    Official Record (kept): {official_city}")
            for idx in range(1, len(code_entries)):
                duplicate_city = code_entries.iloc[idx]['City']
                self.logger.info(f"    Alternate Name (mapped): {duplicate_city}")
        
        self.logger.info(f"\n✓ Created lookup table for {len(dup_codes)} duplicate CityCode entries")
        self.logger.info(f"  All {len(self.city_df)} master records preserved\n")
    
    def fill_missing_address_values(self) -> None:
        """Fill missing values in Alamat2 and Alamat3 with 'UNKNOWN'"""
        self.logger.info("=" * 80)
        self.logger.info("CLEANUP 2: Filling Missing Address Values")
        self.logger.info("=" * 80)
        
        missing_summary = {}
        
        for col in ['Alamat2', 'Alamat3']:
            missing_count = self.asset_df[col].isnull().sum()
            
            if missing_count > 0:
                self.logger.info(f"\n{col}:")
                self.logger.info(f"  Missing values: {missing_count} ({(missing_count/len(self.asset_df)*100):.2f}%)")
                
                # Show sample of missing value rows
                missing_rows = self.asset_df[self.asset_df[col].isnull()]
                self.logger.info(f"  Sample of rows with missing {col}:")
                for idx, row in missing_rows.head(3).iterrows():
                    self.logger.info(f"    Funcloc: {row['Funcloc']}, Alamat1: {row['Alamat1']}, Alamat4: {row['Alamat4']}")
                
                # Fill with 'UNKNOWN'
                self.asset_df[col] = self.asset_df[col].fillna('UNKNOWN')
                missing_summary[col] = missing_count
                
                self.logger.info(f"  ✓ Filled with 'UNKNOWN'")
        
        self.cleanup_report['missing_values_filled'] = missing_summary
        
        if not missing_summary:
            self.logger.info("✓ No missing address values found\n")
        else:
            self.logger.info("")
    
    def create_city_mapping(self) -> Dict[str, str]:
        """Create a mapping of uppercase city names to proper city names"""
        # Create a mapping dictionary for city names
        city_mapping = {}
        
        for city in self.city_df['City'].unique():
            # Map uppercase version to original
            city_upper = city.upper()
            if city_upper not in city_mapping:
                city_mapping[city_upper] = city
        
        return city_mapping
    
    def _normalize_for_fuzzy_match(self, text: str) -> str:
        """Normalize text by removing prefixes, suffixes, special chars and spaces"""
        # Convert to uppercase
        normalized = text.upper().strip()
        
        # Remove common prefixes and suffixes
        prefixes = ['KABUPATEN ', 'KOTA ', 'PROVINSI ']
        suffixes = [', KOTA', ' KOTA']
        
        for prefix in prefixes:
            if normalized.startswith(prefix):
                normalized = normalized[len(prefix):].strip()
        
        for suffix in suffixes:
            if normalized.endswith(suffix):
                normalized = normalized[:-len(suffix)].strip()
        
        # Remove special characters and extra spaces
        normalized = re.sub(r'[^\w\s]', '', normalized)
        normalized = re.sub(r'\s+', '', normalized)
        
        return normalized
    
    def fuzzy_match_orphans(self) -> None:
        """Use fuzzy matching to resolve remaining orphaned records"""
        self.logger.info("\n" + "=" * 80)
        self.logger.info("CLEANUP 4: Fuzzy Matching for Remaining Orphans")
        self.logger.info("=" * 80 + "\n")
        
        master_cities = set(self.city_df['City'].dropna().unique())
        
        # Create normalized lookup: normalized_name -> original_name
        normalized_lookup = {}
        for city in master_cities:
            normalized = self._normalize_for_fuzzy_match(city)
            if normalized and normalized not in normalized_lookup:
                normalized_lookup[normalized] = city
        
        orphaned_count = 0
        fuzzy_corrected = 0
        fuzzy_failed = []
        
        for idx, row in self.asset_df.iterrows():
            alamat4_value = row['Alamat4']
            
            # Skip if null
            if pd.isna(alamat4_value):
                continue
            
            # Skip if already matches master data perfectly
            if alamat4_value in master_cities:
                continue
            
            # If already in lookup table, apply the mapping
            if alamat4_value in self.city_lookup:
                mapped_value = self.city_lookup[alamat4_value]
                self.asset_df.at[idx, 'Alamat4'] = mapped_value
                fuzzy_corrected += 1
                continue
            
            # Try normalized fuzzy match
            alamat4_normalized = self._normalize_for_fuzzy_match(str(alamat4_value))
            
            # Check if normalized version exists in lookup
            if alamat4_normalized in normalized_lookup:
                matched_city = normalized_lookup[alamat4_normalized]
                self.city_lookup[alamat4_value] = matched_city
                self.asset_df.at[idx, 'Alamat4'] = matched_city
                fuzzy_corrected += 1
                continue
            
            # Try fuzzy matching against normalized master cities
            best_match = None
            best_score = 0
            threshold = 85  # Minimum match score
            
            for normalized_city, original_city in normalized_lookup.items():
                score = fuzz.token_set_ratio(alamat4_normalized, normalized_city)
                
                if score > best_score and score >= threshold:
                    best_score = score
                    best_match = original_city
            
            if best_match:
                self.city_lookup[alamat4_value] = best_match
                self.asset_df.at[idx, 'Alamat4'] = best_match
                fuzzy_corrected += 1
                self.logger.info(f"  ✓ Fuzzy matched '{alamat4_value}' → '{best_match}' (score: {best_score})")
            else:
                orphaned_count += 1
                if alamat4_value not in fuzzy_failed:
                    fuzzy_failed.append(alamat4_value)
        
        self.logger.info(f"\n✓ Fuzzy matching corrected: {fuzzy_corrected} records")
        
        # Verify corrections were applied
        if fuzzy_corrected > 0:
            self.logger.info(f"\nVerifying fuzzy matches were applied to dataset...")
            for original, corrected in list(self.city_lookup.items())[-5:]:
                count = (self.asset_df['Alamat4'] == corrected).sum()
                if count > 0:
                    self.logger.info(f"  ✓ '{corrected}' found {count} times in dataset")
        
        if fuzzy_failed:
            self.logger.info(f"\n⚠ {len(fuzzy_failed)} orphaned records could not be matched:")
            for city in sorted(set(fuzzy_failed)):
                count = (self.asset_df['Alamat4'] == city).sum()
                self.logger.info(f"  - '{city}' ({count} records)")
        
        self.cleanup_report['fuzzy_corrected'] = fuzzy_corrected
        self.cleanup_report['orphaned_records_remaining'] = len(fuzzy_failed)
    
    def correct_alamat4_capitalization(self) -> None:
        """Correct capitalization in Alamat4 to match master city data (case-insensitive)"""
        self.logger.info("=" * 80)
        self.logger.info("CLEANUP 3: Correcting Alamat4 City Name Capitalization")
        self.logger.info("=" * 80)
        
        master_cities = set(self.city_df['City'].unique())
        # Create case-insensitive lookup dictionary
        master_cities_upper = {city.upper(): city for city in master_cities}
        
        self.logger.info(f"\nMaster cities in database: {len(master_cities)}\n")
        
        # Track corrections
        corrections = {}
        already_correct = 0
        
        # Process each row
        for idx, row in self.asset_df.iterrows():
            alamat4_value = row['Alamat4']
            
            # Skip null values
            if pd.isna(alamat4_value):
                continue
            
            # Check if already in master (exact match)
            if alamat4_value in master_cities:
                already_correct += 1
                continue
            
            # Convert to string and strip
            alamat4_str = str(alamat4_value).strip()
            corrected_value = None
            
            # Rule 1: Check if it contains ", KOTA" (case-insensitive) - convert to "Kota " prefix
            alamat4_upper = alamat4_str.upper()
            if ', KOTA' in alamat4_upper:
                # Extract city name without ", KOTA"
                city_name = alamat4_upper.replace(', KOTA', '').strip()
                
                # Try to find matching "Kota X" format in master
                for master_city in master_cities:
                    if master_city.upper().startswith('KOTA ') and city_name in master_city.upper():
                        corrected_value = master_city
                        break
                
                # If not found, construct it
                if corrected_value is None:
                    # Try standard format "Kota CityName"
                    test_value = f"Kota {city_name.title()}"
                    if test_value in master_cities:
                        corrected_value = test_value
                    else:
                        # Try with original case pattern but "Kota" prefix
                        for master_city in master_cities:
                            if master_city.upper().replace('KOTA ', '').strip() == city_name:
                                corrected_value = master_city
                                break
            
            # Rule 2: If no ", KOTA" - add "Kabupaten " prefix (case-insensitive)
            if corrected_value is None:
                # First try case-insensitive lookup with Kabupaten prefix
                kabupaten_test = f"KABUPATEN {alamat4_upper}"
                if kabupaten_test in master_cities_upper:
                    corrected_value = master_cities_upper[kabupaten_test]
                else:
                    # Try to find in master cities starting with Kabupaten
                    for master_city in master_cities:
                        if master_city.upper().startswith('KABUPATEN '):
                            # Check if city name matches
                            master_city_name = master_city.upper().replace('KABUPATEN ', '').strip()
                            if master_city_name == alamat4_upper or master_city_name in alamat4_upper or alamat4_upper in master_city_name:
                                corrected_value = master_city
                                break
                    
                    # If still not found, construct with proper case
                    if corrected_value is None:
                        corrected_value = f"Kabupaten {alamat4_str.title()}"
                        if corrected_value not in master_cities:
                            corrected_value = None
            
            # If we have a valid correction and it differs from original
            if corrected_value and corrected_value in master_cities and corrected_value != alamat4_value:
                original_value = alamat4_value
                self.asset_df.at[idx, 'Alamat4'] = corrected_value
                self.city_lookup[original_value] = corrected_value  # Add to lookup table
                
                # Track this correction
                if original_value not in corrections:
                    corrections[original_value] = corrected_value
        
        self.logger.info(f"Already matching master data: {already_correct} rows\n")
        
        if corrections:
            self.logger.info(f"Corrected {len(corrections)} unique city name variants:\n")
            for original, corrected in sorted(corrections.items()):
                affected_rows = (self.asset_df_original['Alamat4'] == original).sum()
                self.logger.info(f"  '{original}' → '{corrected}' ({affected_rows} rows)")
            
            self.cleanup_report['alamat4_corrected'] = len(corrections)
        
        # Check remaining orphaned records
        orphaned = self.asset_df['Alamat4'][~self.asset_df['Alamat4'].isin(master_cities) & 
                                             ~self.asset_df['Alamat4'].isnull()]
        if len(orphaned) > 0:
            unique_orphaned = orphaned.unique()
            self.logger.warning(f"\n⚠ {len(unique_orphaned)} orphaned records still remain (could not match):")
            for city in sorted(unique_orphaned):
                count = (self.asset_df['Alamat4'] == city).sum()
                self.logger.warning(f"  - '{city}' ({count} records)")
            
            self.cleanup_report['orphaned_records_remaining'] = len(unique_orphaned)
        else:
            self.logger.info(f"\n✓ All Alamat4 values now match master data!\n")
            self.cleanup_report['orphaned_records_remaining'] = 0
    
    def save_cleaned_files(self, output_dir: str = None) -> bool:
        """Save cleaned files with timestamp and lookup table"""
        if output_dir is None:
            output_dir = Path(self.city_file).parent
        
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # Save city file (unchanged - no deduplication)
            city_output = output_dir / f"City Indonesia_cleaned_{timestamp}.xlsx"
            self.city_df.to_excel(city_output, sheet_name='Sheet1', index=False)
            self.logger.info(f"\n✓ City Indonesia saved to: {city_output.name}")
            
            # Save asset file (with corrected Alamat4)
            asset_output = output_dir / f"Assessment Data Asset Dummy_cleaned_{timestamp}.xlsx"
            self.asset_df.to_excel(asset_output, sheet_name='Sheet1', index=False)
            self.logger.info(f"✓ Assessment Data Asset saved to: {asset_output.name}")
            
            # Save CityCode lookup table as CSV for reference
            if self.citycode_lookup:
                lookup_df = pd.DataFrame([
                    {'CityCode': code, 'Official_City_Name': city}
                    for code, city in self.citycode_lookup.items()
                ])
                lookup_output = output_dir / f"CityCode_Lookup_Table_{timestamp}.csv"
                lookup_df.to_csv(lookup_output, index=False)
                self.logger.info(f"✓ CityCode Lookup Table saved to: {lookup_output.name}")
            
            # Save City name mapping lookup table as CSV for reference
            if self.city_lookup:
                city_mapping_df = pd.DataFrame([
                    {'Dirty_City_Name': dirty, 'Official_City_Name': official}
                    for dirty, official in self.city_lookup.items()
                ])
                city_mapping_output = output_dir / f"City_Name_Mapping_{timestamp}.csv"
                city_mapping_df.to_csv(city_mapping_output, index=False)
                self.logger.info(f"✓ City Name Mapping saved to: {city_mapping_output.name}")
            
            return True
        except Exception as e:
            self.logger.error(f"Failed to save cleaned files: {str(e)}")
            return False
    
    def generate_cleanup_report(self) -> None:
        """Generate summary report of all cleanup operations"""
        self.logger.info("\n" + "=" * 80)
        self.logger.info("CLEANUP SUMMARY REPORT")
        self.logger.info("=" * 80)
        
        self.logger.info("\n1. DUPLICATE CITYCODE HANDLING")
        self.logger.info(f"   Lookup table entries created: {len(self.citycode_lookup)}")
        self.logger.info(f"   Master data rows preserved: {len(self.city_df)}")
        self.logger.info("   Strategy: All duplicate city records kept, lookup table maps alternates")
        
        self.logger.info("\n2. MISSING VALUE IMPUTATION")
        missing_filled = self.cleanup_report['missing_values_filled']
        if missing_filled:
            for col, count in missing_filled.items():
                self.logger.info(f"   {col}: {count} values filled with 'UNKNOWN'")
        else:
            self.logger.info("   No missing values found")
        
        self.logger.info("\n3. ALAMAT4 CAPITALIZATION CORRECTION")
        self.logger.info(f"   Unique city variants corrected: {self.cleanup_report['alamat4_corrected']}")
        self.logger.info(f"   Orphaned records remaining: {self.cleanup_report['orphaned_records_remaining']}")
        
        if self.cleanup_report['orphaned_records_remaining'] == 0:
            self.logger.info("\n✅ DATA CLEANUP COMPLETE - All referential integrity issues resolved!")
        else:
            self.logger.warning("\n⚠️  DATA CLEANUP COMPLETE - Some orphaned records remain (manual review needed)")
        
        self.logger.info("\n" + "=" * 80)
    
    def run_cleanup(self) -> bool:
        """Run all cleanup operations"""
        if not self.load_files():
            return False
        
        self.remove_duplicate_citycodes()
        self.fill_missing_address_values()
        self.correct_alamat4_capitalization()
        self.fuzzy_match_orphans()
        self.save_cleaned_files()
        self.generate_cleanup_report()
        
        return True


def main():
    """Main entry point"""
    base_path = Path(__file__).parent.parent / 'data'
    city_file = base_path / 'City Indonesia.xlsx'
    asset_file = base_path / 'Assessment Data Asset Dummy.xlsx'
    log_dir = Path(__file__).parent.parent / 'logs'
    
    # Validate files exist
    if not city_file.exists():
        print(f"Error: {city_file} not found")
        return
    if not asset_file.exists():
        print(f"Error: {asset_file} not found")
        return
    
    # Run cleanup
    cleanup = ExcelDataCleanup(str(city_file), str(asset_file), str(log_dir))
    cleanup.run_cleanup()


if __name__ == '__main__':
    main()
