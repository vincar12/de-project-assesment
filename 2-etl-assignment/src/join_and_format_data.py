"""
Join and Format Script

Joins cleaned City and Asset data into a single Excel file with formatted columns.
Generates internal_site_id in format: AAA-BB-CCC
- AAA = CityCode
- BB = RegionalCode
- CCC = running counter (ordered by Funcloc within each city)

Logs invalid/orphaned data and excludes from final output.
"""

import pandas as pd
import logging
from pathlib import Path
from datetime import datetime
from typing import Tuple, List
import sys


class JoinAndFormatData:
    """Joins and formats cleaned data"""
    
    def __init__(self, city_file: str, asset_file: str, log_dir: str = None):
        self.city_file = city_file
        self.asset_file = asset_file
        self.city_df = None
        self.asset_df = None
        self.merged_df = None
        self.invalid_records = []
        self.log_dir = Path(log_dir) if log_dir else Path(__file__).parent.parent / 'logs'
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.logger = self._setup_logger()
        self.join_report = {}
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logging configuration"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = self.log_dir / f"join_and_format_{timestamp}.log"
        
        logger = logging.getLogger(__name__)
        logger.setLevel(logging.INFO)
        
        file_handler = logging.FileHandler(log_file)
        console_handler = logging.StreamHandler()
        
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        logger.addHandler(file_handler)
        logger.addHandler(console_handler)
        
        logger.info(f"Log file: {log_file.name}")
        return logger
    
    def load_files(self) -> bool:
        """Load cleaned Excel files"""
        try:
            self.logger.info("Loading cleaned Excel files...")
            self.city_df = pd.read_excel(self.city_file, sheet_name='Sheet1')
            self.asset_df = pd.read_excel(self.asset_file, sheet_name='Sheet1')
            
            self.logger.info(f"✓ City data loaded: {len(self.city_df)} rows")
            self.logger.info(f"✓ Asset data loaded: {len(self.asset_df)} rows\n")
            return True
        except Exception as e:
            self.logger.error(f"Failed to load files: {str(e)}")
            return False
    
    def validate_before_merge(self) -> None:
        """Validate data before merging"""
        self.logger.info("=" * 80)
        self.logger.info("VALIDATION: Before Merge")
        self.logger.info("=" * 80 + "\n")
        
        # Check for null values in critical columns
        critical_asset_cols = ['Funcloc', 'Alamat4']
        critical_city_cols = ['City', 'CityCode', 'RegionalCode']
        
        for col in critical_asset_cols:
            nulls = self.asset_df[col].isnull().sum()
            if nulls > 0:
                self.logger.warning(f"⚠ Found {nulls} null values in Asset.{col}")
        
        for col in critical_city_cols:
            nulls = self.city_df[col].isnull().sum()
            if nulls > 0:
                self.logger.warning(f"⚠ Found {nulls} null values in City.{col}")
        
        self.logger.info("")
    
    def merge_data(self) -> None:
        """Merge asset and city data on city name"""
        self.logger.info("=" * 80)
        self.logger.info("MERGE: Joining City and Asset Data")
        self.logger.info("=" * 80 + "\n")
        
        # Prepare for merge - rename Alamat4 to City for joining
        asset_for_merge = self.asset_df.copy()
        asset_for_merge = asset_for_merge.rename(columns={
            'Alamat1': 'Address1',
            'Alamat2': 'Address2',
            'Alamat3': 'Address3',
            'Alamat4': 'City'
        })
        
        # Merge on City name
        self.merged_df = asset_for_merge.merge(
            self.city_df[['City', 'CityCode', 'Province', 'Region', 'RegionalCode']],
            on='City',
            how='left'
        )
        
        self.logger.info(f"✓ Merged on 'City' column")
        self.logger.info(f"✓ Result: {len(self.merged_df)} rows\n")
        
        # Identify orphaned records (null CityCode means no match found)
        orphaned = self.merged_df[self.merged_df['CityCode'].isnull()]
        if len(orphaned) > 0:
            self.logger.warning(f"⚠ Found {len(orphaned)} orphaned records (no city match):")
            for idx, row in orphaned.iterrows():
                self.invalid_records.append({
                    'Funcloc': row['Funcloc'],
                    'SiteName': row['SiteName'],
                    'City': row['City'],
                    'Reason': 'No matching city in master data'
                })
                self.logger.warning(f"  - Funcloc: {row['Funcloc']}, City: {row['City']}, SiteName: {row['SiteName']}")
            self.logger.info("")
    
    def generate_internal_site_id(self) -> None:
        """Generate internal_site_id with format AAA-BB-CCC"""
        self.logger.info("=" * 80)
        self.logger.info("FORMAT: Generating Internal Site IDs")
        self.logger.info("=" * 80 + "\n")
        
        # Remove orphaned records
        valid_df = self.merged_df[self.merged_df['CityCode'].notna()].copy()
        
        self.logger.info(f"Processing {len(valid_df)} valid records for ID generation\n")
        
        # Sort by CityCode and Funcloc for counter assignment
        valid_df = valid_df.sort_values(['CityCode', 'Funcloc']).reset_index(drop=True)
        
        # Create counter for each CityCode group
        valid_df['counter'] = valid_df.groupby('CityCode').cumcount() + 1
        
        # Format counter as 3-digit number (CCC)
        valid_df['counter_formatted'] = valid_df['counter'].apply(lambda x: f"{x:03d}")
        
        # Format RegionalCode as 2-digit number (BB)
        valid_df['regional_formatted'] = valid_df['RegionalCode'].apply(lambda x: f"{int(x):02d}" if pd.notna(x) else "00")
        
        # Generate internal_site_id: AAA-BB-CCC
        valid_df['internal_site_id'] = (
            valid_df['CityCode'].astype(str) + '-' +
            valid_df['regional_formatted'] + '-' +
            valid_df['counter_formatted']
        )
        
        self.merged_df = valid_df
        
        self.logger.info(f"✓ Generated internal_site_id for {len(valid_df)} records")
        
        # Show sample IDs
        self.logger.info("\nSample generated IDs:")
        for idx, row in valid_df.head(5).iterrows():
            self.logger.info(f"  {row['internal_site_id']} - {row['SiteName']}")
        
        self.logger.info("")
    
    def select_and_order_columns(self) -> None:
        """Select and order final columns"""
        self.logger.info("=" * 80)
        self.logger.info("FINAL OUTPUT: Selecting Columns")
        self.logger.info("=" * 80 + "\n")
        
        required_columns = [
            'internal_site_id',
            'SiteName',
            'Address1',
            'Address2',
            'Address3',
            'City',
            'Province',
            'Region',
            'Funcloc'
        ]
        
        # Check all columns exist
        missing_cols = [col for col in required_columns if col not in self.merged_df.columns]
        if missing_cols:
            self.logger.error(f"✗ Missing columns: {missing_cols}")
            return False
        
        # Select and reorder columns
        self.merged_df = self.merged_df[required_columns].copy()
        
        # Convert Funcloc to string to prevent Excel scientific notation (1E+11)
        self.merged_df['Funcloc'] = self.merged_df['Funcloc'].astype(str)
        
        self.logger.info(f"✓ Selected {len(required_columns)} columns:")
        for col in required_columns:
            self.logger.info(f"  - {col}")
        
        self.logger.info(f"\nFinal dataset: {len(self.merged_df)} rows × {len(required_columns)} columns\n")
        return True
    
    def validate_final_data(self) -> None:
        """Validate final merged data"""
        self.logger.info("=" * 80)
        self.logger.info("VALIDATION: Final Data Quality")
        self.logger.info("=" * 80 + "\n")
        
        # Check for null values
        null_summary = self.merged_df.isnull().sum()
        has_nulls = null_summary[null_summary > 0]
        
        if len(has_nulls) == 0:
            self.logger.info("✓ No null values in final dataset\n")
        else:
            self.logger.warning("⚠ Null values found:")
            for col, count in has_nulls.items():
                pct = (count / len(self.merged_df)) * 100
                self.logger.warning(f"  - {col}: {count} ({pct:.2f}%)\n")
        
        # Check for duplicate internal_site_id
        duplicates = self.merged_df[self.merged_df.duplicated(subset=['internal_site_id'], keep=False)]
        if len(duplicates) == 0:
            self.logger.info("✓ No duplicate internal_site_id values\n")
        else:
            self.logger.warning(f"⚠ Found {len(duplicates)} duplicate internal_site_id values\n")
    
    def save_final_excel(self, output_file: str = None) -> bool:
        """Save final merged data to Excel"""
        try:
            if output_file is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_file = Path(self.city_file).parent / f"Merged_Site_Data_{timestamp}.xlsx"
            else:
                output_file = Path(output_file)
            
            self.logger.info("=" * 80)
            self.logger.info("SAVE: Writing Final Excel File")
            self.logger.info("=" * 80 + "\n")
            
            self.merged_df.to_excel(output_file, sheet_name='Sites', index=False)
            
            self.logger.info(f"✓ Saved to: {output_file.name}")
            self.logger.info(f"  File path: {output_file}")
            self.logger.info(f"  Rows: {len(self.merged_df)}")
            self.logger.info(f"  Columns: {len(self.merged_df.columns)}\n")
            
            self.join_report['output_file'] = str(output_file)
            return True
        except Exception as e:
            self.logger.error(f"Failed to save Excel file: {str(e)}")
            return False
    
    def log_invalid_records(self) -> None:
        """Log invalid records to a separate file"""
        if not self.invalid_records:
            self.logger.info("✓ No invalid records to log\n")
            return
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            invalid_file = Path(self.city_file).parent / f"Invalid_Records_{timestamp}.xlsx"
            
            invalid_df = pd.DataFrame(self.invalid_records)
            invalid_df.to_excel(invalid_file, sheet_name='Invalid', index=False)
            
            self.logger.info("=" * 80)
            self.logger.info("INVALID RECORDS LOG")
            self.logger.info("=" * 80 + "\n")
            self.logger.info(f"✓ Logged {len(self.invalid_records)} invalid records to: {invalid_file.name}\n")
            
            self.join_report['invalid_records_file'] = str(invalid_file)
        except Exception as e:
            self.logger.error(f"Failed to save invalid records: {str(e)}")
    
    def generate_final_report(self) -> None:
        """Generate final summary report"""
        self.logger.info("=" * 80)
        self.logger.info("FINAL SUMMARY")
        self.logger.info("=" * 80 + "\n")
        
        self.logger.info(f"Input Records:")
        self.logger.info(f"  - Asset records: {len(self.asset_df)}")
        self.logger.info(f"  - City records: {len(self.city_df)}\n")
        
        self.logger.info(f"Output Records:")
        self.logger.info(f"  - Valid merged records: {len(self.merged_df)}")
        self.logger.info(f"  - Invalid/orphaned records: {len(self.invalid_records)}\n")
        
        self.logger.info(f"Files Created:")
        if 'output_file' in self.join_report:
            self.logger.info(f"  - {Path(self.join_report['output_file']).name}")
        if 'invalid_records_file' in self.join_report:
            self.logger.info(f"  - {Path(self.join_report['invalid_records_file']).name}")
        
        self.logger.info("")
    
    def run(self, output_file: str = None) -> bool:
        """Run the complete join and format process"""
        if not self.load_files():
            return False
        
        self.validate_before_merge()
        self.merge_data()
        self.generate_internal_site_id()
        
        if not self.select_and_order_columns():
            return False
        
        self.validate_final_data()
        self.log_invalid_records()
        self.save_final_excel(output_file)
        self.generate_final_report()
        
        return True


def main():
    """Main entry point"""
    base_path = Path(__file__).parent.parent / 'data'
    
    # Find the most recent cleaned files
    city_files = sorted(base_path.glob('City Indonesia_cleaned_*.xlsx'))
    asset_files = sorted(base_path.glob('Assessment Data Asset Dummy_cleaned_*.xlsx'))
    
    if not city_files or not asset_files:
        print("Error: Cleaned Excel files not found. Run cleanup_excel_data.py first.")
        sys.exit(1)
    
    # Use the most recent files
    city_file = str(city_files[-1])
    asset_file = str(asset_files[-1])
    
    print(f"Using cleaned files:")
    print(f"  City: {Path(city_file).name}")
    print(f"  Asset: {Path(asset_file).name}\n")
    
    # Create output directory if needed
    log_dir = Path(__file__).parent.parent / 'logs'
    
    # Run join and format
    joiner = JoinAndFormatData(city_file, asset_file, log_dir=log_dir)
    success = joiner.run()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
