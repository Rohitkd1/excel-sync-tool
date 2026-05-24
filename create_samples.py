"""Generate sample Excel files for testing the Excel Data Sync Pro application."""
import pandas as pd
from pathlib import Path

output_dir = Path("sample_data")
output_dir.mkdir(exist_ok=True)

# Source file: employee data from HR system
source_data = {
    'Employee_ID': [
        'EMP001', 'EMP002', 'EMP003', 'EMP004', 'EMP005',
        'EMP006', 'EMP007', 'EMP008', 'EMP009', 'EMP010',
        'EMP011', 'EMP012'
    ],
    'Employee_Name': [
        'John Smith', 'Jane Doe', 'Robert Johnson', 'Emily Davis',
        'Michael Brown', 'Sarah Wilson', 'David Lee', 'Lisa Anderson',
        'James Taylor', 'Maria Garcia', 'Thomas White', 'Jennifer Martinez'
    ],
    'Department': [
        'Engineering', 'Marketing', 'Engineering', 'HR',
        'Finance', 'Marketing', 'Engineering', 'HR',
        'Finance', 'Engineering', 'Marketing', 'HR'
    ],
    'Salary': [
        85000, 72000, 90000, 65000, 78000,
        71000, 88000, 64000, 82000, 92000,
        69000, 67000
    ],
    'Email': [
        'john.smith@company.com', 'jane.doe@company.com',
        'robert.johnson@company.com', 'emily.davis@company.com',
        'michael.brown@company.com', 'sarah.wilson@company.com',
        'david.lee@company.com', 'lisa.anderson@company.com',
        'james.taylor@company.com', 'maria.garcia@company.com',
        'thomas.white@company.com', 'jennifer.martinez@company.com'
    ]
}

# Target file: payroll system with slight variations in names
target_data = {
    'Emp_ID': [
        'EMP001', 'EMP002', 'EMP003', 'EMP004', 'EMP005',
        'EMP006', 'EMP007', 'EMP008', 'EMP009', 'EMP010',
        'EMP013', 'EMP014'
    ],
    'Full Name': [
        'john smith', ' Jane Doe ', 'ROBERT JOHNSON', 'Emily  Davis',
        'Michael Brown', 'Sarah  Wilson', 'David Lee', 'Lisa Anderson',
        'James Taylor', 'Maria Garcia', 'Chris Evans', 'Amanda Clark'
    ],
    'Dept': [
        'Eng', 'Mkt', 'Eng', 'Human Resources',
        'Fin', 'Mkt', 'Eng', 'Human Resources',
        'Fin', 'Eng', 'Sales', 'IT'
    ],
    'Current_Salary': [
        80000, 70000, 85000, 62000, 75000,
        68000, 85000, 60000, 79000, 88000,
        73000, 76000
    ],
    'Contact_Email': [
        'john.smith@company.com', '', 'r.johnson@company.com',
        'emily.d@company.com', 'michael.brown@company.com',
        'sarah.w@company.com', 'david.lee@company.com',
        'lisa.a@company.com', 'james.t@company.com',
        'maria.g@company.com', 'chris.e@company.com',
        'amanda.c@company.com'
    ]
}

source_df = pd.DataFrame(source_data)
target_df = pd.DataFrame(target_data)

source_df.to_excel(output_dir / "source_employees.xlsx", index=False, sheet_name="HR_Data")
target_df.to_excel(output_dir / "target_payroll.xlsx", index=False, sheet_name="Payroll")

print(f"Created: {output_dir / 'source_employees.xlsx'}")
print(f"Created: {output_dir / 'target_payroll.xlsx'}")
print("Sample files generated successfully!")
