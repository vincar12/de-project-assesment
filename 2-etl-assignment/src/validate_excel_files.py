"""
Excel File Validator
Validates two Excel files:
1. City Indonesia.xlsx - Master data file containing city information
2. Assessment Data Asset Dummy.xlsx - Data file with referential integrity to cities
"""

import pandas as pd
import openpyxl
from pathlib import Path
from typing import Dict, List, Tuple
import sys
import logging
from datetime import datetime


class ExcelValidator:
    """Validates Excel files for data integrity and quality"""
    
    def __init__(self, city_file: str, asset_file: str, log_dir: str = None):
        self.city_file = city_file
        self.asset_file = asset_file
        self.city_df = None
        self.asset_df = None
        self.validation_results = {
            'city_file': {},
            'asset_file': {},
            'referential_integrity': {}
        }
        self.errors = []
        self.warnings = []
        
        # Setup logging
        if log_dir is None:
            log_dir = Path(city_file).parent.parent / 'logs'
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger = self._setup_logger()
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logger with both file and console handlers"""
        logger = logging.getLogger('ExcelValidator')
        logger.setLevel(logging.DEBUG)
        
        # Clear existing handlers
        logger.handlers = []
        
        # Create formatters
        file_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        console_formatter = logging.Formatter(
            '%(message)s'
        )
        
        # Create file handler
        log_filename = self.log_dir / f'validation_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'
        file_handler = logging.FileHandler(log_filename)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
        
        # Create console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(console_formatter)
        logger.addHandler(console_handler)
        
        self.log_file = log_filename
        return logger
    
    def load_files(self) -> bool:
        """Load Excel files"""
        try:
            self.logger.info("=" * 80)
            self.logger.info("EXCEL FILE VALIDATION STARTED")
            self.logger.info("=" * 80)
            self.logger.info(f"City file: {self.city_file}")
            self.logger.info(f"Asset file: {self.asset_file}")
            self.logger.info(f"Log file: {self.log_file}")
            self.logger.info("")
            
            self.logger.info("Loading Excel files...")
            self.city_df = pd.read_excel(self.city_file, sheet_name='Sheet1')
            self.asset_df = pd.read_excel(self.asset_file, sheet_name='Sheet1')
            
            self.logger.info("✓ Files loaded successfully")
            self.logger.debug(f"City Indonesia: {self.city_df.shape[0]} rows, {self.city_df.shape[1]} columns")
            self.logger.debug(f"Assessment Data Asset: {self.asset_df.shape[0]} rows, {self.asset_df.shape[1]} columns")
            self.logger.info("")
            return True
        except Exception as e:
            self.logger.error(f"Failed to load files: {str(e)}", exc_info=True)
            self.errors.append(f"Failed to load files: {str(e)}")
            return False
    
    def validate_city_file(self) -> None:
        """Validate City Indonesia master data file"""
        self.logger.info("=" * 80)
        self.logger.info("VALIDATING: City Indonesia.xlsx (Master Data)")
        self.logger.info("=" * 80)
        
        # Check required fields
        required_fields = ['City', 'CityCode', 'Province', 'Region', 'RegionalCode']
        self.validation_results['city_file']['required_fields'] = self._check_required_fields(
            self.city_df, required_fields, "City Indonesia"
        )
        
        # Check for duplicates
        self.validation_results['city_file']['duplicates'] = self._check_duplicates(
            self.city_df, 'City', "City Indonesia"
        )
        self.validation_results['city_file']['citycode_duplicates'] = self._check_duplicates(
            self.city_df, 'CityCode', "City Indonesia"
        )
        
        # Check for missing values
        self.validation_results['city_file']['missing_values'] = self._check_missing_values(
            self.city_df, "City Indonesia"
        )
        
        # Validate data formats
        self.validation_results['city_file']['data_formats'] = self._validate_city_formats()
        
        # Validate RegionalCode numeric range
        self.validation_results['city_file']['regional_code_range'] = self._validate_regional_code_range()
        
        # Validate CityCode format
        self.validation_results['city_file']['citycode_format'] = self._validate_citycode_format()
    
    def validate_asset_file(self) -> None:
        """Validate Assessment Data Asset file"""
        self.logger.info("=" * 80)
        self.logger.info("VALIDATING: Assessment Data Asset Dummy.xlsx")
        self.logger.info("=" * 80)
        
        # Check required fields
        required_fields = ['Funcloc', 'Alamat1', 'Alamat2', 'Alamat3', 'Alamat4', 'SiteName']
        self.validation_results['asset_file']['required_fields'] = self._check_required_fields(
            self.asset_df, required_fields, "Assessment Data Asset"
        )
        
        # Check for duplicates
        self.validation_results['asset_file']['funcloc_duplicates'] = self._check_duplicates(
            self.asset_df, 'Funcloc', "Assessment Data Asset"
        )
        
        # Check for missing values
        self.validation_results['asset_file']['missing_values'] = self._check_missing_values(
            self.asset_df, "Assessment Data Asset"
        )
        
        # Validate data formats
        self.validation_results['asset_file']['data_formats'] = self._validate_asset_formats()
        
        # Validate Funcloc numeric range
        self.validation_results['asset_file']['funcloc_range'] = self._validate_funcloc_range()
    
    def validate_referential_integrity(self) -> None:
        """Validate referential integrity: Alamat4 references City"""
        self.logger.info("=" * 80)
        self.logger.info("VALIDATING: Referential Integrity")
        self.logger.info("=" * 80)
        self.logger.info("Checking: Assessment Data Asset (Alamat4) -> City Indonesia (City)")
        self.logger.info("")
        
        master_cities = set(self.city_df['City'].dropna().unique())
        asset_cities = self.asset_df['Alamat4'].dropna()
        
        # Find orphaned records (references that don't exist in master)
        orphaned = asset_cities[~asset_cities.isin(master_cities)]
        
        if len(orphaned) == 0:
            self.logger.info("✓ All Alamat4 values exist in City Indonesia master data")
            self.validation_results['referential_integrity']['orphaned_records'] = {
                'status': 'PASS',
                'count': 0,
                'message': 'All references are valid'
            }
        else:
            unique_orphaned = orphaned.unique()
            self.logger.warning(f"✗ Found {len(unique_orphaned)} orphaned city references")
            self.logger.debug(f"Affected rows: {len(orphaned)}")
            for city in sorted(unique_orphaned)[:20]:  # Log first 20
                count = (self.asset_df['Alamat4'] == city).sum()
                self.logger.debug(f"  - '{city}' ({count} records)")
            if len(unique_orphaned) > 20:
                self.logger.debug(f"  ... and {len(unique_orphaned) - 20} more orphaned cities")
            
            self.validation_results['referential_integrity']['orphaned_records'] = {
                'status': 'FAIL',
                'count': len(unique_orphaned),
                'orphaned_cities': sorted(unique_orphaned.tolist()),
                'affected_rows': len(orphaned)
            }
            self.errors.append(
                f"Referential integrity violation: {len(unique_orphaned)} orphaned city "
                f"references in Alamat4 column"
            )
        
        # Check for null values in Alamat4
        null_alamat4 = self.asset_df['Alamat4'].isnull().sum()
        if null_alamat4 > 0:
            self.logger.warning(f"⚠ Found {null_alamat4} NULL values in Alamat4")
            self.warnings.append(f"Found {null_alamat4} NULL values in Alamat4 (foreign key column)")
        
        self.logger.info("")
    
    def _check_required_fields(self, df: pd.DataFrame, required_fields: List[str], 
                               file_name: str) -> Dict:
        """Check if all required fields exist"""
        missing_fields = [field for field in required_fields if field not in df.columns]
        
        if not missing_fields:
            self.logger.info(f"✓ All required fields present in {file_name}")
            self.logger.debug(f"  Fields: {', '.join(required_fields)}")
            self.logger.info("")
            return {'status': 'PASS', 'fields': required_fields}
        else:
            self.logger.error(f"✗ Missing required fields in {file_name}:")
            for field in missing_fields:
                self.logger.error(f"  - {field}")
            self.errors.append(f"Missing fields in {file_name}: {missing_fields}")
            return {
                'status': 'FAIL',
                'missing_fields': missing_fields,
                'expected': required_fields
            }
    
    def _check_duplicates(self, df: pd.DataFrame, column: str, file_name: str) -> Dict:
        """Check for duplicate values in a column"""
        duplicates = df[df.duplicated(subset=[column], keep=False)]
        
        if len(duplicates) == 0:
            self.logger.info(f"✓ No duplicate values in '{column}' ({file_name})")
            self.logger.info("")
            return {'status': 'PASS', 'count': 0}
        else:
            dup_values = duplicates[column].value_counts()
            self.logger.warning(f"✗ Found {len(dup_values)} duplicate values in '{column}':")
            for value, count in dup_values.head(10).items():
                self.logger.debug(f"  - {value}: {count} occurrences")
            if len(dup_values) > 10:
                self.logger.debug(f"  ... and {len(dup_values) - 10} more")
            self.logger.info("")
            
            self.errors.append(f"Duplicate values in {file_name}.{column}: {len(dup_values)} unique duplicates")
            return {
                'status': 'FAIL',
                'count': len(duplicates),
                'unique_duplicates': len(dup_values)
            }
    
    def _check_missing_values(self, df: pd.DataFrame, file_name: str) -> Dict:
        """Check for missing values"""
        missing = df.isnull().sum()
        missing_summary = missing[missing > 0]
        
        if len(missing_summary) == 0:
            self.logger.info(f"✓ No missing values in {file_name}")
            self.logger.info("")
            return {'status': 'PASS', 'missing_count': 0}
        else:
            self.logger.warning(f"⚠ Found missing values in {file_name}:")
            for column, count in missing_summary.items():
                pct = (count / len(df)) * 100
                self.logger.debug(f"  - {column}: {count} ({pct:.2f}%)")
            self.logger.info("")
            self.warnings.append(f"Missing values found in {file_name}: {missing_summary.to_dict()}")
            return {
                'status': 'WARNING',
                'missing_values': missing_summary.to_dict(),
                'total_rows': len(df)
            }
    
    def _validate_city_formats(self) -> Dict:
        """Validate data formats in City Indonesia file"""
        issues = {}
        
        # City should be string and non-empty
        empty_cities = (self.city_df['City'].astype(str).str.strip() == '').sum()
        if empty_cities > 0:
            issues['empty_cities'] = empty_cities
            self.logger.warning(f"Found {empty_cities} empty city names")
            self.errors.append(f"Found {empty_cities} empty city names")
        
        # CityCode should be 2-3 characters
        invalid_citycodes = self.city_df['CityCode'][
            (self.city_df['CityCode'].astype(str).str.len() < 2) | 
            (self.city_df['CityCode'].astype(str).str.len() > 3)
        ]
        if len(invalid_citycodes) > 0:
            issues['invalid_citycode_length'] = len(invalid_citycodes)
            self.logger.warning(f"Found {len(invalid_citycodes)} CityCode with unexpected length (expected 2-3)")
            self.warnings.append(f"Found {len(invalid_citycodes)} CityCode with unexpected length (expected 2-3)")
        
        # Province should be string
        if self.city_df['Province'].dtype != 'object':
            issues['province_not_string'] = True
            self.logger.warning("Province column is not string type")
            self.warnings.append("Province column is not string type")
        
        if not issues:
            self.logger.info("✓ All data formats valid in City Indonesia file")
            self.logger.info("")
            return {'status': 'PASS'}
        else:
            self.logger.warning(f"⚠ Format issues found in City Indonesia file:")
            for issue, detail in issues.items():
                self.logger.debug(f"  - {issue}: {detail}")
            self.logger.info("")
            return {'status': 'WARNING', 'issues': issues}
    
    def _validate_asset_formats(self) -> Dict:
        """Validate data formats in Assessment Data Asset file"""
        issues = {}
        
        # SiteName should be string and non-empty
        empty_sitenames = (self.asset_df['SiteName'].astype(str).str.strip() == '').sum()
        if empty_sitenames > 0:
            issues['empty_sitenames'] = empty_sitenames
            self.logger.warning(f"Found {empty_sitenames} empty SiteName values")
            self.warnings.append(f"Found {empty_sitenames} empty SiteName values")
        
        # Alamat1, Alamat2, Alamat3, Alamat4 should be strings
        for col in ['Alamat1', 'Alamat2', 'Alamat3', 'Alamat4']:
            if self.asset_df[col].dtype not in ['object', 'str']:
                issues[f'{col}_not_string'] = True
                self.logger.warning(f"{col} column is not string type")
                self.warnings.append(f"{col} column is not string type")
        
        if not issues:
            self.logger.info("✓ All data formats valid in Assessment Data Asset file")
            self.logger.info("")
            return {'status': 'PASS'}
        else:
            self.logger.warning(f"⚠ Format issues found in Assessment Data Asset file:")
            for issue, detail in issues.items():
                self.logger.debug(f"  - {issue}: {detail}")
            self.logger.info("")
            return {'status': 'WARNING', 'issues': issues}
    
    def _validate_regional_code_range(self) -> Dict:
        """Validate RegionalCode numeric range"""
        regional_codes = self.city_df['RegionalCode']
        
        min_code = regional_codes.min()
        max_code = regional_codes.max()
        
        # Check if codes are positive integers
        non_positive = (regional_codes <= 0).sum()
        non_integer = regional_codes[regional_codes != regional_codes.astype(int)].shape[0]
        
        issues = {}
        if non_positive > 0:
            issues['non_positive_codes'] = non_positive
            self.logger.error(f"Found {non_positive} non-positive RegionalCode values")
            self.errors.append(f"Found {non_positive} non-positive RegionalCode values")
        
        self.logger.info(f"✓ RegionalCode range: {min_code} to {max_code}")
        self.logger.debug(f"  Total unique codes: {regional_codes.nunique()}")
        self.logger.info("")
        
        if issues:
            return {'status': 'FAIL', 'min': min_code, 'max': max_code, 'issues': issues}
        else:
            return {'status': 'PASS', 'min': int(min_code), 'max': int(max_code), 
                   'unique_count': int(regional_codes.nunique())}
    
    def _validate_citycode_format(self) -> Dict:
        """Validate CityCode format (should be 2-3 uppercase letters)"""
        citycodes = self.city_df['CityCode'].astype(str)
        
        # Check if alphanumeric
        non_alnum = citycodes[~citycodes.str.isalnum()]
        
        # Check length
        lengths = citycodes.str.len()
        invalid_length = citycodes[(lengths < 2) | (lengths > 3)]
        
        issues = {}
        if len(non_alnum) > 0:
            issues['non_alphanumeric'] = len(non_alnum)
            self.logger.warning(f"Found {len(non_alnum)} CityCode with non-alphanumeric characters")
            self.warnings.append(f"Found {len(non_alnum)} CityCode with non-alphanumeric characters")
        
        if len(invalid_length) > 0:
            issues['invalid_length'] = len(invalid_length)
            self.logger.warning(f"Found {len(invalid_length)} CityCode with length not in 2-3")
            self.warnings.append(f"Found {len(invalid_length)} CityCode with length not in 2-3")
        
        self.logger.info(f"✓ CityCode length distribution:")
        for length, count in lengths.value_counts().sort_index().items():
            self.logger.debug(f"  - {length} characters: {count} codes")
        self.logger.info("")
        
        if issues:
            return {'status': 'WARNING', 'issues': issues}
        else:
            return {'status': 'PASS', 'format_verified': True}
    
    def _validate_funcloc_range(self) -> Dict:
        """Validate Funcloc numeric range"""
        funclocs = self.asset_df['Funcloc']
        
        min_funcloc = funclocs.min()
        max_funcloc = funclocs.max()
        
        # Check if all are positive integers
        non_positive = (funclocs <= 0).sum()
        non_integer = funclocs[funclocs != funclocs.astype(int)].shape[0]
        
        issues = {}
        if non_positive > 0:
            issues['non_positive_funclocs'] = non_positive
            self.logger.error(f"Found {non_positive} non-positive Funcloc values")
            self.errors.append(f"Found {non_positive} non-positive Funcloc values")
        
        if non_integer > 0:
            issues['non_integer_funclocs'] = non_integer
            self.logger.error(f"Found {non_integer} non-integer Funcloc values")
            self.errors.append(f"Found {non_integer} non-integer Funcloc values")
        
        self.logger.info(f"✓ Funcloc range: {min_funcloc} to {max_funcloc}")
        self.logger.debug(f"  Total unique records: {funclocs.nunique()}")
        self.logger.info("")
        
        if issues:
            return {'status': 'FAIL', 'min': min_funcloc, 'max': max_funcloc, 'issues': issues}
        else:
            return {'status': 'PASS', 'min': int(min_funcloc), 'max': int(max_funcloc),
                   'total_records': int(funclocs.nunique())}
    
    def generate_report(self) -> None:
        """Generate validation report"""
        self.logger.info("=" * 80)
        self.logger.info("VALIDATION SUMMARY")
        self.logger.info("=" * 80)
        
        total_issues = len(self.errors) + len(self.warnings)
        
        if self.errors:
            self.logger.error(f"❌ ERRORS ({len(self.errors)}):")
            for i, error in enumerate(self.errors, 1):
                self.logger.error(f"  {i}. {error}")
        
        if self.warnings:
            self.logger.warning(f"⚠️  WARNINGS ({len(self.warnings)}):")
            for i, warning in enumerate(self.warnings, 1):
                self.logger.warning(f"  {i}. {warning}")
        
        if not self.errors and not self.warnings:
            self.logger.info("✅ ALL VALIDATIONS PASSED!")
        
        self.logger.info("")
        self.logger.info("=" * 80)
        self.logger.info("DETAILED RESULTS")
        self.logger.info("=" * 80)
        
        self.logger.info("\nCity Indonesia File:")
        for key, result in self.validation_results['city_file'].items():
            status = result.get('status', 'UNKNOWN')
            self.logger.debug(f"  {key}: {status}")
        
        self.logger.info("\nAssessment Data Asset File:")
        for key, result in self.validation_results['asset_file'].items():
            status = result.get('status', 'UNKNOWN')
            self.logger.debug(f"  {key}: {status}")
        
        self.logger.info("\nReferential Integrity:")
        for key, result in self.validation_results['referential_integrity'].items():
            status = result.get('status', 'UNKNOWN')
            self.logger.debug(f"  {key}: {status}")
        
        self.logger.info("=" * 80)
        self.logger.info(f"Validation completed. Log file: {self.log_file}")
        self.logger.info("=" * 80)
    
    def run_validation(self) -> bool:
        """Run all validations"""
        if not self.load_files():
            self.generate_report()
            return False
        
        self.validate_city_file()
        self.validate_asset_file()
        self.validate_referential_integrity()
        self.generate_report()
        
        return len(self.errors) == 0


def main():
    """Main entry point"""
    # Define file paths
    base_path = Path(__file__).parent.parent / 'data'
    city_file = base_path / 'City Indonesia.xlsx'
    asset_file = base_path / 'Assessment Data Asset Dummy.xlsx'
    log_dir = Path(__file__).parent.parent / 'logs'
    
    # Check if files exist
    if not city_file.exists():
        print(f"Error: {city_file} not found")
        sys.exit(1)
    if not asset_file.exists():
        print(f"Error: {asset_file} not found")
        sys.exit(1)
    
    # Run validation
    validator = ExcelValidator(str(city_file), str(asset_file), str(log_dir))
    success = validator.run_validation()
    
    # Exit with appropriate code
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
