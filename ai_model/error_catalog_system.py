"""
error_catalog_system.py
Error Catalog Database System with Real Data
"""

import sqlite3
import json
from typing import Dict, List, Optional


# ==========================
# Database Schema
# ==========================

def init_error_catalog_db(db_path='data/electro_fahes.db'):
    """Initialize error catalog tables"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    
    # Create error catalog table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS error_catalog (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            error_code TEXT NOT NULL,
            error_name TEXT NOT NULL,
            description TEXT,
            severity TEXT,
            solution TEXT,
            estimated_cost TEXT,
            technical_details TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(company, error_code)
        );
    """)
    
    # Create index for faster lookups
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_company_error 
        ON error_catalog(company, error_code);
    """)
    
    conn.commit()
    conn.close()
    print("✓ Error catalog database initialized")


# ==========================
# ERROR CATALOG DATA - REAL DATA FROM USER
# ==========================

ERROR_CATALOGS = {
    'growatt': [
        {
            'error_code': 'No AC Connection',
            'error_name': 'No AC Connection',
            'description': 'No utility grid-connected or utility grid power failure',
            'severity': 'High',
            'solution': 'This error normally happens during a grid failure. If you still have electricity connected to your property, check your AC isolator or circuit breaker. If both the isolator and CB are on and the problem continues, submit a maintenance service request.',
            'estimated_cost': '$50-150',
            'technical_details': 'Grid connection lost or AC breaker tripped'
        },
        {
            'error_code': 'No Power Output',
            'error_name': 'No Power Output',
            'description': 'Solar inverter shows no power output, leaving solar panels inactive. Possible causes: Grid Disconnection, Inverter Failure, Faulty Wiring',
            'severity': 'Critical',
            'solution': '1. Check the connection to the solar grid. 2. Check the inverter for error codes or messages. 3. If the issue continues, contact an expert for further diagnostics.',
            'estimated_cost': '$100-300',
            'technical_details': 'Complete power output failure'
        },
        {
            'error_code': 'Low Power Output',
            'error_name': 'Low Power Output',
            'description': 'Inverter is working but not generating expected amount of power. Possible causes: Shading, Dirt and Dust, Inverter Efficiency, Panel Aging',
            'severity': 'Medium',
            'solution': '1. Conduct shading analysis and remove blocking objects. 2. Clean solar panels according to manufacturer guidelines. 3. Schedule regular maintenance to replace worn-out parts. 4. Monitor inverter efficiency using display or online monitoring.',
            'estimated_cost': '$50-200',
            'technical_details': 'Reduced energy production below expected levels'
        },
        {
            'error_code': 'Inverter Error Codes',
            'error_name': 'Generic Inverter Error',
            'description': 'Solar inverter displays error codes indicating malfunction. Possible causes: Internal Faults, Software Updates, Electrical Issues',
            'severity': 'Medium',
            'solution': '1. Check inverters manual to understand error code meaning. 2. For internal faults, consult expert technician or manufacturer for repair/replacement options.',
            'estimated_cost': '$80-250',
            'technical_details': 'System malfunction detected'
        },
        {
            'error_code': 'Overheating',
            'error_name': 'Inverter Overheating',
            'description': 'Solar inverter turns excessively hot - safety concern. Possible causes: High Ambient Temperatures, Inadequate Ventilation, Dust and Debris',
            'severity': 'High',
            'solution': '1. Ensure inverter is installed in well-ventilated location. 2. Regularly clean dust/debris from vents. 3. Install shade or cover to protect from direct sunlight.',
            'estimated_cost': '$30-100',
            'technical_details': 'Temperature exceeds safe operating range'
        },
        {
            'error_code': 'Ground Faults',
            'error_name': 'Ground Fault Detected',
            'description': 'Ground faults causing electrical safety problems and inverter shutdown. Possible causes: Moisture and Corrosion, Wiring Problems',
            'severity': 'Critical',
            'solution': '1. Check wiring for loose/damaged wires. 2. Ensure wires and connections stay dry, address moisture. 3. Check for corrosion regularly and replace corroded parts. 4. If issue continues, contact expert.',
            'estimated_cost': '$100-350',
            'technical_details': 'Ground fault current detected'
        },
        {
            'error_code': 'AC V outrange',
            'error_name': 'AC Voltage Out of Range',
            'description': 'Utility grid voltage is out of permissible range',
            'severity': 'Medium',
            'solution': 'This issue may happen mostly in summer months if there is a lot of solar in your location. If problem persists, submit maintenance service request.',
            'estimated_cost': '$80-200',
            'technical_details': 'Grid voltage outside acceptable limits'
        },
        {
            'error_code': 'AC F outrange',
            'error_name': 'AC Frequency Out of Range',
            'description': 'Utility grid frequency is out of range',
            'severity': 'High',
            'solution': 'This issue may happen mainly in summer months if there is a lot of solar in your location. If problem continues, submit maintenance service request.',
            'estimated_cost': '$80-200',
            'technical_details': 'Grid frequency outside acceptable limits'
        },
        {
            'error_code': 'Over Temperature',
            'error_name': 'Temperature Out of Range',
            'description': 'Inverter temperature exceeds safe operating range',
            'severity': 'High',
            'solution': 'Restart the inverter. If still present, contact Growatt services. NOTE: Make sure the inverter is not covered, causing it to overheat.',
            'estimated_cost': '$40-120',
            'technical_details': 'Thermal protection activated'
        },
        {
            'error_code': 'PV isolation low',
            'error_name': 'PV Isolation Low',
            'description': 'Insulation problem detected in PV system',
            'severity': 'High',
            'solution': 'Submit a maintenance service request to your installer',
            'estimated_cost': '$150-400',
            'technical_details': 'PV isolation resistance below threshold'
        },
        {
            'error_code': 'Output high DCI',
            'error_name': 'Output High DC Current',
            'description': 'Output current DC offset too high',
            'severity': 'Medium',
            'solution': 'Restart the inverter. If problem continues, submit maintenance service request.',
            'estimated_cost': '$80-200',
            'technical_details': 'DC current offset exceeds limits'
        },
        {
            'error_code': 'Residual 1 high',
            'error_name': 'Residual Current High',
            'description': 'Leakage current too high',
            'severity': 'High',
            'solution': 'Restart the inverter. If problem continues, submit maintenance service request.',
            'estimated_cost': '$100-300',
            'technical_details': 'Excessive leakage current detected'
        },
        {
            'error_code': 'PV voltage high',
            'error_name': 'PV Voltage High',
            'description': 'DC input voltage exceeds maximum tolerable value',
            'severity': 'Critical',
            'solution': 'Disconnect the DC switch immediately and switch off the system. Submit maintenance service request.',
            'estimated_cost': '$120-350',
            'technical_details': 'PV voltage above maximum threshold'
        },
        {
            'error_code': 'Autotest failed',
            'error_name': 'Auto Test Failed',
            'description': 'System auto-test failed',
            'severity': 'Medium',
            'solution': 'Restart the inverter and the fault will clear.',
            'estimated_cost': '$50-150',
            'technical_details': 'Self-test procedure failed'
        },
        {
            'error_code': '100',
            'error_name': 'Voltage Fault',
            'description': 'Voltage fault detected',
            'severity': 'High',
            'solution': 'Submit maintenance service request to your installer',
            'estimated_cost': '$80-200',
            'technical_details': 'System voltage fault'
        },
        {
            'error_code': '101',
            'error_name': 'Communication Fault',
            'description': 'Communication fault between components',
            'severity': 'Medium',
            'solution': 'Turn off DC switch and make inverter totally shut down. Turn on DC switch to see if error still exists. If error continues, submit maintenance service request.',
            'estimated_cost': '$60-180',
            'technical_details': 'Inter-component communication failure'
        },
        {
            'error_code': '102',
            'error_name': 'Consistent Fault',
            'description': 'Data received by master and slave processors are different',
            'severity': 'High',
            'solution': 'Turn off DC switch and make inverter totally shut down. Turn on DC switch to see if error still exists. If error persists, submit maintenance service request.',
            'estimated_cost': '$100-250',
            'technical_details': 'Processor data mismatch'
        },
        {
            'error_code': '116',
            'error_name': 'EEPROM Fault',
            'description': 'Failure in reading or writing EEPROM',
            'severity': 'High',
            'solution': '1. Check when error appears: if only in morning, contact Growatt. 2. If error appears all day: restart inverter. If fault sustained, control board needs replacement. Submit maintenance service request.',
            'estimated_cost': '$150-400',
            'technical_details': 'EEPROM read/write failure'
        },
        {
            'error_code': '117',
            'error_name': 'Relay Fault',
            'description': 'Problem with relay circuit',
            'severity': 'High',
            'solution': 'Restart the inverter. If problem still continues, submit maintenance service request.',
            'estimated_cost': '$120-300',
            'technical_details': 'Relay circuit malfunction'
        },
        {
            'error_code': '118',
            'error_name': 'Init Model Fault',
            'description': 'Initialization model fault',
            'severity': 'High',
            'solution': 'Submit maintenance service request to your installer',
            'estimated_cost': '$100-280',
            'technical_details': 'System initialization failure'
        },
        {
            'error_code': '119',
            'error_name': 'GCFI Device Damage',
            'description': 'GCFI device inside inverter malfunctioning',
            'severity': 'Critical',
            'solution': 'Restart inverter 2-3 times, check if error still exists. If error persists, submit maintenance service request.',
            'estimated_cost': '$150-450',
            'technical_details': 'Ground Fault Circuit Interrupter damaged'
        },
        {
            'error_code': '120',
            'error_name': 'HCT Fault',
            'description': 'Problem with current sensor',
            'severity': 'High',
            'solution': 'Restart the inverter. If error continues, submit maintenance service request.',
            'estimated_cost': '$100-250',
            'technical_details': 'Current sensor malfunction'
        },
        {
            'error_code': '121',
            'error_name': 'Communication Fault',
            'description': 'Master processor cannot receive data from slave processor',
            'severity': 'High',
            'solution': 'See instructions for errors 101 and 102.',
            'estimated_cost': '$80-220',
            'technical_details': 'Master-slave communication failure'
        },
        {
            'error_code': '122',
            'error_name': 'Bus Voltage Too High',
            'description': 'Internal bus voltage exceeds safe limits',
            'severity': 'Critical',
            'solution': 'Submit maintenance service request to your installer',
            'estimated_cost': '$150-400',
            'technical_details': 'Bus voltage above threshold'
        },
        {
            'error_code': '201',
            'error_name': 'Residual I High',
            'description': 'Leakage current too high',
            'severity': 'High',
            'solution': '1. Restart the inverter. 2. If error message still exists, contact Growatt.',
            'estimated_cost': '$100-300',
            'technical_details': 'Excessive residual current'
        },
        {
            'error_code': '202',
            'error_name': 'PV Voltage High',
            'description': 'DC input voltage exceeds maximum tolerable value',
            'severity': 'Critical',
            'solution': '1. Disconnect DC switch immediately. 2. Check voltage of each PV string with multimeter. 3. If voltage of PV string is lower than 550V, contact Growatt services.',
            'estimated_cost': '$120-350',
            'technical_details': 'PV voltage > 550V'
        },
        {
            'error_code': '203',
            'error_name': 'PV Isolation Low',
            'description': 'Insulation problem in PV system',
            'severity': 'Critical',
            'solution': '1. Check if panel enclosure is grounded properly. 2. Check if inverter is grounded properly. 3. Check if DC breaker gets wet. 4. Check impedance of PV(+) & PV(-) between ground (must be more than 25kΩ or 550kΩ). If error persists, contact Growatt.',
            'estimated_cost': '$150-500',
            'technical_details': 'PV isolation resistance too low'
        },
        {
            'error_code': '300',
            'error_name': 'AC V Outrange',
            'description': 'AC voltage out of range',
            'severity': 'High',
            'solution': 'Switch off DC switch. Check AC wiring, especially neutral and ground wire. Check grid voltage complies with local grid standards. Restart inverter. If problem exists, contact Growatt.',
            'estimated_cost': '$80-250',
            'technical_details': 'Grid voltage outside acceptable range'
        },
        {
            'error_code': '302',
            'error_name': 'No AC Connection',
            'description': 'No AC connection detected',
            'severity': 'High',
            'solution': 'Check AC wiring. Check the status of AC breaker.',
            'estimated_cost': '$60-180',
            'technical_details': 'AC grid connection lost'
        },
        {
            'error_code': '303',
            'error_name': 'PE Abnormal',
            'description': 'Voltage of Neutral and PE above 30V',
            'severity': 'High',
            'solution': '1. Check voltage of Neutral and PE. 2. Check AC wiring. 3. Restart inverter. If error message still exists, contact manufacturer.',
            'estimated_cost': '$80-220',
            'technical_details': 'Neutral-PE voltage > 30V'
        },
        {
            'error_code': '304',
            'error_name': 'AC F Outrange',
            'description': 'Utility grid frequency out of permissible range',
            'severity': 'High',
            'solution': 'Switch off DC switch. Check AC wiring, especially neutral and ground wire. Check grid frequency complies with local standards. Restart inverter. If problem exists, contact Growatt.',
            'estimated_cost': '$80-250',
            'technical_details': 'Grid frequency outside acceptable range'
        },
        {
            'error_code': '407',
            'error_name': 'Auto Test Failed',
            'description': 'Auto test did not pass',
            'severity': 'Medium',
            'solution': 'Restart the inverter and repeat Auto Test. If problem still exists, contact Growatt.',
            'estimated_cost': '$60-180',
            'technical_details': 'System auto-test failure'
        },
        {
            'error_code': 'W203',
            'error_name': 'Warning: PV Circuit Short',
            'description': 'PV1 or PV2 circuit short detected',
            'severity': 'High',
            'solution': 'Check PV panel polarity. Restart inverter. If warning still exists, contact Growatt customer service to replace POWER board.',
            'estimated_cost': '$150-400',
            'technical_details': 'PV circuit short circuit'
        },
        {
            'error_code': 'W204',
            'error_name': 'Warning: Dry Connect Abnormal',
            'description': 'Dry connect function abnormal',
            'severity': 'Medium',
            'solution': '1. After shutdown, check dry connect wiring. 2. If error message still exists, contact manufacturer.',
            'estimated_cost': '$60-150',
            'technical_details': 'Dry contact malfunction'
        },
        {
            'error_code': 'W205',
            'error_name': 'Warning: PV Boost Broken',
            'description': 'PV1 or PV2 boost broken',
            'severity': 'High',
            'solution': 'Restart the inverter. If warning still exists, contact Growatt customer service to replace power board.',
            'estimated_cost': '$200-500',
            'technical_details': 'PV boost converter failure'
        },
        {
            'error_code': 'W207',
            'error_name': 'Warning: USB Over-Current',
            'description': 'USB over-current detected',
            'severity': 'Low',
            'solution': '1. Unplug U disk or monitor. 2. Re-access U disk or monitor after shutdown. 3. If error message still exists, contact manufacturer.',
            'estimated_cost': '$20-50',
            'technical_details': 'USB port over-current'
        },
        {
            'error_code': 'W401',
            'error_name': 'Warning: Meter Communication Abnormal',
            'description': 'Inverter communication with Meter abnormal',
            'severity': 'Low',
            'solution': '1. Check if meter is on. 2. Check if inverter and meter connection is normal.',
            'estimated_cost': '$40-100',
            'technical_details': 'Meter communication failure'
        },
        {
            'error_code': 'W404',
            'error_name': 'Warning: EEPROM Abnormal',
            'description': 'EEPROM abnormal',
            'severity': 'Medium',
            'solution': 'Restart the inverter. If warning still exists, contact Growatt customer service to replace M3 board.',
            'estimated_cost': '$150-400',
            'technical_details': 'EEPROM malfunction'
        },
        {
            'error_code': 'W405',
            'error_name': 'Warning: Firmware Version Inconsistent',
            'description': 'Firmware version is not consistent',
            'severity': 'Low',
            'solution': 'Update the right version of the firmware.',
            'estimated_cost': '$30-80',
            'technical_details': 'Firmware version mismatch'
        },
        {
            'error_code': '402',
            'error_name': 'Output High DCI',
            'description': 'Output DC current too high',
            'severity': 'High',
            'solution': 'Restart the inverter. If problem still exists, contact Growatt.',
            'estimated_cost': '$80-220',
            'technical_details': 'DC current injection exceeds limits'
        },
        {
            'error_code': '404',
            'error_name': 'Bus Sample Fault',
            'description': 'Bus sampling fault',
            'severity': 'High',
            'solution': 'Restart the inverter. If problem still exists, contact Growatt.',
            'estimated_cost': '$100-250',
            'technical_details': 'Bus voltage sampling error'
        },
        {
            'error_code': '405',
            'error_name': 'Relay Fault',
            'description': 'Relay malfunction',
            'severity': 'High',
            'solution': 'Restart the inverter. If problem still exists, contact Growatt.',
            'estimated_cost': '$120-300',
            'technical_details': 'Relay operation failure'
        },
        {
            'error_code': '408',
            'error_name': 'Over Temperature',
            'description': 'Inverter over temperature',
            'severity': 'High',
            'solution': 'If ambient temperature of inverter is lower than 60°C, restart inverter. If error message still exists, contact Growatt.',
            'estimated_cost': '$50-150',
            'technical_details': 'Temperature > 60°C'
        },
        {
            'error_code': '409',
            'error_name': 'Bus Over Voltage',
            'description': 'Bus voltage too high',
            'severity': 'Critical',
            'solution': 'Restart the inverter. If problem still exists, contact Growatt.',
            'estimated_cost': '$150-400',
            'technical_details': 'Bus voltage exceeds maximum'
        },
        {
            'error_code': '411',
            'error_name': 'DSP-M3 Communication Abnormal',
            'description': 'DSP communicates with M3 abnormal',
            'severity': 'High',
            'solution': 'Restart inverter. If problem persists, update DSP&M3 firmware. Change DSP board or M3 board if needed. Contact Growatt if issue continues.',
            'estimated_cost': '$180-500',
            'technical_details': 'DSP-M3 communication failure'
        },
        {
            'error_code': '414',
            'error_name': 'EEPROM Fault',
            'description': 'EEPROM fault detected',
            'severity': 'High',
            'solution': 'Restart the inverter. If problem still exists, contact Growatt.',
            'estimated_cost': '$150-400',
            'technical_details': 'EEPROM read/write error'
        },
        {
            'error_code': '417',
            'error_name': 'Data Sampling Inconsistent',
            'description': 'Data sampled by DSP and redundant M3 is not the same',
            'severity': 'High',
            'solution': 'Restart the inverter. If problem still exists, contact Growatt.',
            'estimated_cost': '$120-350',
            'technical_details': 'DSP-M3 data mismatch'
        },
        {
            'error_code': '420',
            'error_name': 'GFCI Fault',
            'description': 'Ground Fault Circuit Interrupter fault',
            'severity': 'Critical',
            'solution': 'Restart the inverter. If problem still exists, change power board or contact Growatt.',
            'estimated_cost': '$200-600',
            'technical_details': 'GFCI protection triggered'
        },
    ],
    
    'felicity': [
        {
            'error_code': 'F08',
            'error_name': 'GFDI Relay Failure',
            'description': 'Ground Fault Detection Interrupter relay failure',
            'severity': 'Critical',
            'solution': 'When inverter is in Split phase (120/240Vac) or three-phase system (120/208Vac), the backup load port N line needs to connect ground. If fault still exists, contact for help.',
            'estimated_cost': '$150-400',
            'technical_details': 'GFDI relay malfunction'
        },
        {
            'error_code': 'F13',
            'error_name': 'Working Mode Changed',
            'description': 'Grid type/frequency changed or battery mode changed to No battery mode',
            'severity': 'Low',
            'solution': 'Generally will disappear automatically. If still same, turn off DC and AC switch, wait one minute, then turn on DC/AC switch. Seek help if cannot return to normal state.',
            'estimated_cost': '$30-80',
            'technical_details': 'System work mode changed'
        },
        {
            'error_code': 'F18',
            'error_name': 'AC Over Current (Hardware)',
            'description': 'AC side over current fault detected by hardware',
            'severity': 'High',
            'solution': 'Check whether backup load power and common load power are within range. Restart and check whether normal. Seek help if cannot return to normal state.',
            'estimated_cost': '$100-300',
            'technical_details': 'AC over-current hardware protection'
        },
        {
            'error_code': 'F20',
            'error_name': 'DC Over Current (Hardware)',
            'description': 'DC side over current fault detected by hardware',
            'severity': 'High',
            'solution': 'Check PV module connect and battery connect. When in off-grid mode, reduce load power if starting with big power load. Turn off DC and AC switch, wait one minute, then turn on. Seek help if cannot return to normal.',
            'estimated_cost': '$100-300',
            'technical_details': 'DC over-current hardware protection'
        },
        {
            'error_code': 'F22',
            'error_name': 'Emergency Stop Fault',
            'description': 'Emergency stop triggered',
            'severity': 'Critical',
            'solution': 'Contact your installer for help.',
            'estimated_cost': '$150-400',
            'technical_details': 'Emergency stop activated'
        },
        {
            'error_code': 'F23',
            'error_name': 'AC Leakage Current Transient',
            'description': 'AC leakage current is transient over current',
            'severity': 'High',
            'solution': 'Check PV side cable ground connection. Restart the system 2-3 times. If fault still exists, contact for help.',
            'estimated_cost': '$100-350',
            'technical_details': 'Leakage current fault detected'
        },
        {
            'error_code': 'F24',
            'error_name': 'DC Insulation Impedance Failure',
            'description': 'DC insulation impedance failure',
            'severity': 'Critical',
            'solution': 'Check connection of PV panels and inverter is firmly and correctly connected. Check whether PE cable of inverter is connected to ground. Seek help if cannot return to normal state.',
            'estimated_cost': '$150-500',
            'technical_details': 'DC insulation resistance too low'
        },
        {
            'error_code': 'F26',
            'error_name': 'DC Busbar Unbalanced',
            'description': 'DC busbar is unbalanced',
            'severity': 'Medium',
            'solution': 'Wait for a while and check whether normal. When hybrid in split phase mode with big load difference between L1 and L2, it will report F26. Restart system 2-3 times. Seek help if cannot return to normal state.',
            'estimated_cost': '$80-200',
            'technical_details': 'DC busbar voltage unbalance'
        },
        {
            'error_code': 'F29',
            'error_name': 'Parallel CANBus Fault',
            'description': 'Parallel CANBus communication fault',
            'severity': 'Medium',
            'solution': 'When in parallel mode, check parallel communication cable connection and hybrid inverter communication address setting. During startup period, inverters will report F29 and will disappear when all inverters are ON. If fault still exists, contact for help.',
            'estimated_cost': '$60-180',
            'technical_details': 'Parallel system CAN communication error'
        },
        {
            'error_code': 'F34',
            'error_name': 'AC Overcurrent Fault',
            'description': 'AC overcurrent protection triggered',
            'severity': 'High',
            'solution': 'Check the backup load connected, make sure it is in allowed power range. If fault still exists, contact for help.',
            'estimated_cost': '$80-250',
            'technical_details': 'AC current exceeds limits'
        },
        {
            'error_code': 'F35',
            'error_name': 'No AC Grid',
            'description': 'No utility grid detected',
            'severity': 'High',
            'solution': 'Confirm grid is lost or not. Check grid connection is good or not. Check switch between inverter and grid is on or not. Seek help if cannot return to normal state.',
            'estimated_cost': '$50-150',
            'technical_details': 'Grid connection lost'
        },
        {
            'error_code': 'F41',
            'error_name': 'Parallel System Stop',
            'description': 'Parallel system stopped',
            'severity': 'High',
            'solution': 'Check hybrid inverter working status. If there is 1 pcs hybrid inverter in OFF status, other hybrid inverters may report F41 fault in parallel system. If fault still exists, contact for help.',
            'estimated_cost': '$100-300',
            'technical_details': 'Parallel system shutdown'
        },
        {
            'error_code': 'F42',
            'error_name': 'AC Line Low Voltage',
            'description': 'Grid voltage too low',
            'severity': 'High',
            'solution': 'Check AC voltage is in range of standard voltage in specification. Check whether grid AC cables are firmly and correctly connected. Seek help if cannot return to normal state.',
            'estimated_cost': '$80-220',
            'technical_details': 'Grid voltage below threshold'
        },
        {
            'error_code': 'F47',
            'error_name': 'AC Over Frequency',
            'description': 'Grid frequency too high',
            'severity': 'High',
            'solution': 'Check frequency is in range of specification or not. Check whether AC cables are firmly and correctly connected. Seek help if cannot return to normal state.',
            'estimated_cost': '$80-220',
            'technical_details': 'Grid frequency above limits'
        },
        {
            'error_code': 'F48',
            'error_name': 'AC Lower Frequency',
            'description': 'Grid frequency too low',
            'severity': 'High',
            'solution': 'Check frequency is in range of specification or not. Check whether AC cables are firmly and correctly connected. Seek help if cannot return to normal state.',
            'estimated_cost': '$80-220',
            'technical_details': 'Grid frequency below limits'
        },
        {
            'error_code': 'F56',
            'error_name': 'DC Busbar Voltage Too Low',
            'description': 'Battery voltage low',
            'severity': 'Medium',
            'solution': 'Check whether battery voltage is too low. If battery voltage is too low, use PV or grid to charge the battery. Seek help if cannot return to normal state.',
            'estimated_cost': '$60-180',
            'technical_details': 'DC busbar voltage below minimum'
        },
        {
            'error_code': 'F58',
            'error_name': 'BMS Communication Fault',
            'description': 'Communication between hybrid inverter and battery BMS disconnected',
            'severity': 'High',
            'solution': 'Tells communication between hybrid inverter and battery BMS disconnected when BMS_Err-Stop is active. If you do not want to see this, you can disable BMS_Err-Stop item on LCD. If fault still exists, contact for help.',
            'estimated_cost': '$80-250',
            'technical_details': 'Battery Management System communication failure'
        },
        {
            'error_code': 'F63',
            'error_name': 'ARC Fault',
            'description': 'Arc fault detected (US market only)',
            'severity': 'Critical',
            'solution': 'Check PV module cable connection and clear the fault. Seek help if cannot return to normal state.',
            'estimated_cost': '$150-400',
            'technical_details': 'Arc fault detection triggered'
        },
        {
            'error_code': 'F64',
            'error_name': 'Heat Sink High Temperature',
            'description': 'Heat sink temperature is too high',
            'severity': 'High',
            'solution': 'Check whether work environment temperature is too high. Turn off inverter for 10 mins and restart. Seek help if cannot return to normal state.',
            'estimated_cost': '$50-150',
            'technical_details': 'Heat sink over temperature'
        },
        {
            'error_code': '01',
            'error_name': 'Bus Voltage Too High',
            'description': 'AC surge or internal components failed',
            'severity': 'Critical',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$150-400',
            'technical_details': 'Bus voltage exceeds maximum'
        },
        {
            'error_code': '02',
            'error_name': 'Bus Voltage Too Low',
            'description': 'Internal components failed',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$120-350',
            'technical_details': 'Bus voltage below minimum'
        },
        {
            'error_code': '03',
            'error_name': 'Bus Soft Start Fail',
            'description': 'Internal components failed',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$150-400',
            'technical_details': 'Bus soft start failure'
        },
        {
            'error_code': '04',
            'error_name': 'Inverter Soft Start Fail',
            'description': 'Internal components failed',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$150-400',
            'technical_details': 'Inverter soft start failure'
        },
        {
            'error_code': '05',
            'error_name': 'Over Current (Software)',
            'description': 'Over current or surge detected by software',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$100-300',
            'technical_details': 'Software detected over current'
        },
        {
            'error_code': '06',
            'error_name': 'Over Current (Hardware)',
            'description': 'Over current or surge detected by hardware',
            'severity': 'Critical',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$120-350',
            'technical_details': 'Hardware detected over current'
        },
        {
            'error_code': '07',
            'error_name': 'Output Voltage Too Low',
            'description': 'Output voltage is too low',
            'severity': 'High',
            'solution': 'Reduce the connected load. Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$80-250',
            'technical_details': 'Output voltage below threshold'
        },
        {
            'error_code': '08',
            'error_name': 'Output Voltage Too High',
            'description': 'Output voltage is too high',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$80-250',
            'technical_details': 'Output voltage above threshold'
        },
        {
            'error_code': '09',
            'error_name': 'Output Short Circuit',
            'description': 'Output short circuited',
            'severity': 'Critical',
            'solution': 'Check if wiring is connected well and remove abnormal load.',
            'estimated_cost': '$100-300',
            'technical_details': 'Short circuit detected at output'
        },
        {
            'error_code': '10',
            'error_name': 'Overload Timeout',
            'description': 'Overload time out',
            'severity': 'High',
            'solution': 'Reduce the connected load by switching off some equipment.',
            'estimated_cost': '$50-150',
            'technical_details': 'Sustained overload condition'
        },
        {
            'error_code': '11',
            'error_name': 'Battery Voltage Too High',
            'description': 'Battery voltage is too high',
            'severity': 'High',
            'solution': 'Check if spec and quantity of batteries meet requirements.',
            'estimated_cost': '$80-220',
            'technical_details': 'Battery voltage exceeds limits'
        },
        {
            'error_code': '12',
            'error_name': 'DCDC Circuit Over Current',
            'description': 'Over current happen at DCDC circuit',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$120-350',
            'technical_details': 'DCDC converter over current'
        },
        {
            'error_code': '13',
            'error_name': 'PV Voltage Too High',
            'description': 'PV voltage is too high',
            'severity': 'Critical',
            'solution': 'Reduce the number of PV modules in series.',
            'estimated_cost': '$100-280',
            'technical_details': 'PV voltage exceeds maximum'
        },
        {
            'error_code': '14',
            'error_name': 'PV Port Short Circuit',
            'description': 'Short circuit at PV port',
            'severity': 'Critical',
            'solution': 'Check if wiring is connected well.',
            'estimated_cost': '$120-350',
            'technical_details': 'PV input short circuit'
        },
        {
            'error_code': '15',
            'error_name': 'PV Power Abnormal',
            'description': 'PV power is abnormal',
            'severity': 'High',
            'solution': 'Reduce the number of PV modules.',
            'estimated_cost': '$80-220',
            'technical_details': 'PV power outside normal range'
        },
        {
            'error_code': '16',
            'error_name': 'PV Port Over Current',
            'description': 'Over current at PV port',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$100-300',
            'technical_details': 'PV input over current'
        },
        {
            'error_code': '17',
            'error_name': 'Fan Locked',
            'description': 'Fan is locked',
            'severity': 'Medium',
            'solution': 'Check if wiring is connected well. Replace the fan.',
            'estimated_cost': '$40-100',
            'technical_details': 'Cooling fan failure'
        },
        {
            'error_code': '18',
            'error_name': 'PV Circuit Over Temperature',
            'description': 'Over temperature at PV circuit',
            'severity': 'High',
            'solution': 'Check if air flow is blocked or ambient temperature is too high.',
            'estimated_cost': '$50-150',
            'technical_details': 'PV circuit temperature exceeded'
        },
        {
            'error_code': '19',
            'error_name': 'Battery Circuit Over Temperature',
            'description': 'Over temperature at battery circuit',
            'severity': 'High',
            'solution': 'Check if air flow is blocked or ambient temperature is too high.',
            'estimated_cost': '$50-150',
            'technical_details': 'Battery circuit temperature exceeded'
        },
        {
            'error_code': '20',
            'error_name': 'Inverter Circuit Over Temperature',
            'description': 'Over temperature at inverter circuit',
            'severity': 'High',
            'solution': 'Check if air flow is blocked or ambient temperature is too high.',
            'estimated_cost': '$50-150',
            'technical_details': 'Inverter circuit temperature exceeded'
        },
        {
            'error_code': '21',
            'error_name': 'Inner Temperature Over',
            'description': 'Inner temperature exceeded',
            'severity': 'High',
            'solution': 'Check if air flow is blocked or ambient temperature is too high.',
            'estimated_cost': '$50-150',
            'technical_details': 'Internal temperature too high'
        },
        {
            'error_code': '22',
            'error_name': 'DCDC Current Sensor Failed',
            'description': 'DCDC current sensor failed',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$120-300',
            'technical_details': 'DCDC current sensor malfunction'
        },
        {
            'error_code': '23',
            'error_name': 'No.2 DCDC Current Sensor Failed',
            'description': 'Second DCDC current sensor failed',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$120-300',
            'technical_details': 'Secondary DCDC sensor malfunction'
        },
        {
            'error_code': '24',
            'error_name': 'Inverter Current Sensor Failed',
            'description': 'Inverter current sensor failed',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$120-300',
            'technical_details': 'Inverter current sensor malfunction'
        },
        {
            'error_code': '25',
            'error_name': 'OP Current Sensor Failed',
            'description': 'OP current sensor failed',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$120-300',
            'technical_details': 'Output current sensor malfunction'
        },
        {
            'error_code': '26',
            'error_name': 'Sharing Current Sensor Failed',
            'description': 'Sharing current sensor failed',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$120-300',
            'technical_details': 'Parallel sharing sensor malfunction'
        },
        {
            'error_code': '27',
            'error_name': 'AC Wires Inversely Connected',
            'description': 'AC input and output wires are inversely connected',
            'severity': 'Critical',
            'solution': 'Check AC input/output wires. For parallel installation, ensure correct wiring and restart inverters.',
            'estimated_cost': '$60-180',
            'technical_details': 'AC polarity reversed'
        },
        {
            'error_code': '28',
            'error_name': 'Single Unit in Parallel System',
            'description': 'Single unit is installed to parallel system',
            'severity': 'Medium',
            'solution': 'Check wiring connection. For parallel installation, ensure correct connection and restart inverters.',
            'estimated_cost': '$50-150',
            'technical_details': 'Parallel configuration error'
        },
        {
            'error_code': '29',
            'error_name': 'DCDC Soft Start Fail',
            'description': 'DC/DC soft start fail',
            'severity': 'High',
            'solution': 'Restart the unit. If error persists, return to repair center.',
            'estimated_cost': '$150-400',
            'technical_details': 'DCDC soft start failure'
        },
        {
            'error_code': '30',
            'error_name': 'CAN Data Loss',
            'description': 'CAN data loss',
            'severity': 'High',
            'solution': 'Check communication cables and restart the inverter.',
            'estimated_cost': '$60-180',
            'technical_details': 'CAN bus communication lost'
        },
        {
            'error_code': '31',
            'error_name': 'Host Data Loss',
            'description': 'Host data loss',
            'severity': 'High',
            'solution': 'Check communication cables and restart the inverter.',
            'estimated_cost': '$60-180',
            'technical_details': 'Host communication lost'
        },
        {
            'error_code': '32',
            'error_name': 'Synchronization Data Loss',
            'description': 'Synchronization data loss',
            'severity': 'Medium',
            'solution': 'Restart the inverter.',
            'estimated_cost': '$50-120',
            'technical_details': 'Sync signal lost'
        },
        {
            'error_code': '33',
            'error_name': 'Current Feedback Detected',
            'description': 'Current feedback into the inverter is detected',
            'severity': 'High',
            'solution': 'Check if L/N cables are connected reversely. Ensure proper sharing cables and phase system.',
            'estimated_cost': '$60-180',
            'technical_details': 'Reverse current detected'
        },
        {
            'error_code': '34',
            'error_name': 'Firmware Version Mismatch',
            'description': 'The firmware version is not the same',
            'severity': 'Medium',
            'solution': 'Update all inverter firmware to same version. Check LCD setting and CPU firmware.',
            'estimated_cost': '$40-100',
            'technical_details': 'Firmware version inconsistent'
        },
        {
            'error_code': '35',
            'error_name': 'Output Current Different',
            'description': 'Output current of each inverter is different',
            'severity': 'High',
            'solution': 'Check sharing cables and restart the inverter.',
            'estimated_cost': '$60-180',
            'technical_details': 'Parallel current unbalance'
        },
        {
            'error_code': '36',
            'error_name': 'AC Output Mode Different',
            'description': 'AC output mode setting is different',
            'severity': 'Medium',
            'solution': 'Switch off inverter, check LCD setting (program 28), ensure consistent three-phase settings.',
            'estimated_cost': '$30-80',
            'technical_details': 'Output mode mismatch'
        },
    ],
    
    'sako': [
        {
            'error_code': '01',
            'error_name': 'Battery Connection Issue',
            'description': 'Battery connection problem detected',
            'severity': 'High',
            'solution': 'Ensure that the battery is properly connected and that the voltage is within the acceptable range for your inverter model.',
            'estimated_cost': '$50-150',
            'technical_details': 'Battery connection or voltage issue'
        },
        {
            'error_code': '04',
            'error_name': 'Low Battery Voltage',
            'description': 'Battery voltage drops below required level (e.g., below 24V for 3kW system)',
            'severity': 'High',
            'solution': 'Check the battery status and recharge if necessary. Ensure battery voltage is within specifications.',
            'estimated_cost': '$60-180',
            'technical_details': 'Battery voltage < 24V (for 3kW system)'
        },
        {
            'error_code': '09',
            'error_name': 'Overload Condition',
            'description': 'Load connected to inverter exceeds its rated capacity',
            'severity': 'High',
            'solution': 'Reduce the load and reset the inverter to clear the error.',
            'estimated_cost': '$40-100',
            'technical_details': 'Load exceeds rated capacity'
        },
        {
            'error_code': '51',
            'error_name': 'Communication Failure',
            'description': 'Communication failure between inverter and connected devices',
            'severity': 'Medium',
            'solution': 'Check all connections and ensure that the communication settings are correctly configured.',
            'estimated_cost': '$60-150',
            'technical_details': 'Device communication error'
        },
        {
            'error_code': '57',
            'error_name': 'Temperature Issue',
            'description': 'Overheating detected',
            'severity': 'High',
            'solution': 'Ensure that the inverter is in a well-ventilated area and not exposed to direct sunlight or excessive heat.',
            'estimated_cost': '$50-120',
            'technical_details': 'Inverter overheating'
        },
    ],
    
    'sorotech': [
        # WAITING FOR SOROTECH DATA
    ],
    
    'deye': [
        # WAITING FOR DEYE DATA
    ],
    
    'raggie': [
        # WAITING FOR RAGGIE DATA
    ],
    
    'daxtromn': [
        {
            'error_code': '01',
            'error_name': 'Fan Locked (Inverter Off)',
            'description': 'Fan is locked when inverter is off',
            'severity': 'Medium',
            'solution': 'Check fan connections and ensure fan is not obstructed. Replace fan if necessary.',
            'estimated_cost': '$40-100',
            'technical_details': 'Cooling fan locked while off'
        },
        {
            'error_code': '02',
            'error_name': 'Over Temperature',
            'description': 'Inverter temperature exceeded safe limits',
            'severity': 'High',
            'solution': 'Ensure proper ventilation. Check ambient temperature. Turn off inverter to cool down. Clean cooling fans and vents.',
            'estimated_cost': '$50-150',
            'technical_details': 'Temperature protection activated'
        },
        {
            'error_code': '03',
            'error_name': 'Battery Voltage Too High',
            'description': 'Battery voltage is too high',
            'severity': 'High',
            'solution': 'Check battery specifications and charging settings. Verify battery type configuration. Stop charging immediately.',
            'estimated_cost': '$80-220',
            'technical_details': 'Battery over-voltage protection'
        },
        {
            'error_code': '04',
            'error_name': 'Battery Voltage Too Low',
            'description': 'Battery voltage is too low',
            'severity': 'High',
            'solution': 'Charge the battery immediately. Check battery health and connections. Verify low voltage cutoff settings.',
            'estimated_cost': '$50-150',
            'technical_details': 'Battery under-voltage protection'
        },
        {
            'error_code': '05',
            'error_name': 'Output Short Circuit / Over Temperature',
            'description': 'Output short circuited or over temperature detected by internal converter components',
            'severity': 'Critical',
            'solution': 'Check output wiring for short circuits. Verify load connections. Ensure proper ventilation. Allow system to cool down.',
            'estimated_cost': '$100-350',
            'technical_details': 'Output protection triggered'
        },
        {
            'error_code': '06',
            'error_name': 'Output Voltage Too High',
            'description': 'Output voltage exceeds safe limits',
            'severity': 'High',
            'solution': 'Check output voltage settings. Verify load requirements. Restart inverter. If persists, contact service center.',
            'estimated_cost': '$80-250',
            'technical_details': 'Output over-voltage protection'
        },
        {
            'error_code': '07',
            'error_name': 'Overload Timeout',
            'description': 'Overload condition exceeded time limit',
            'severity': 'High',
            'solution': 'Reduce connected load. Disconnect some appliances. Check for motor starting or surge loads.',
            'estimated_cost': '$40-100',
            'technical_details': 'Sustained overload protection'
        },
        {
            'error_code': '08',
            'error_name': 'Bus Voltage Too High',
            'description': 'Internal bus voltage is too high',
            'severity': 'Critical',
            'solution': 'Restart the inverter. Check AC input voltage. If error persists, contact service center.',
            'estimated_cost': '$150-400',
            'technical_details': 'Bus over-voltage protection'
        },
        {
            'error_code': '09',
            'error_name': 'Bus Soft Start Failed',
            'description': 'Bus soft start process failed',
            'severity': 'High',
            'solution': 'Restart the inverter. Check power connections. If error persists, contact service center.',
            'estimated_cost': '$150-400',
            'technical_details': 'Soft start failure'
        },
        {
            'error_code': '11',
            'error_name': 'Main Relay Failed',
            'description': 'Main relay malfunction',
            'severity': 'Critical',
            'solution': 'Restart the inverter. If error persists, main relay needs replacement. Contact service center.',
            'estimated_cost': '$150-400',
            'technical_details': 'Main relay circuit failure'
        },
        {
            'error_code': '51',
            'error_name': 'Over Current or Surge',
            'description': 'Over current or surge detected',
            'severity': 'Critical',
            'solution': 'Check for short circuits in wiring. Verify load connections. Restart inverter after resolving issue.',
            'estimated_cost': '$100-300',
            'technical_details': 'Over-current protection triggered'
        },
        {
            'error_code': '52',
            'error_name': 'Bus Voltage Too Low',
            'description': 'Bus voltage is too low',
            'severity': 'High',
            'solution': 'Check input power supply. Verify battery voltage. Restart the inverter.',
            'estimated_cost': '$80-220',
            'technical_details': 'Bus under-voltage protection'
        },
        {
            'error_code': '53',
            'error_name': 'Inverter Soft Start Failed',
            'description': 'Inverter soft start process failed',
            'severity': 'High',
            'solution': 'Restart the inverter. Disconnect all loads and try again. If error persists, contact service center.',
            'estimated_cost': '$150-400',
            'technical_details': 'Inverter soft start failure'
        },
        {
            'error_code': '55',
            'error_name': 'Over DC Voltage in AC Output',
            'description': 'Excessive DC voltage detected in AC output',
            'severity': 'Critical',
            'solution': 'Restart the inverter immediately. Check output wiring. If error persists, contact service center.',
            'estimated_cost': '$120-350',
            'technical_details': 'DC injection in AC output'
        },
        {
            'error_code': '56',
            'error_name': 'Battery Connection Open',
            'description': 'Battery connection is open or disconnected',
            'severity': 'Critical',
            'solution': 'Check battery cable connections. Verify battery breaker/switch is ON. Inspect battery terminals.',
            'estimated_cost': '$40-120',
            'technical_details': 'Battery circuit open'
        },
        {
            'error_code': '57',
            'error_name': 'Current Sensor Failed',
            'description': 'Current sensor malfunction',
            'severity': 'High',
            'solution': 'Restart the inverter. If error persists, current sensor needs replacement. Contact service center.',
            'estimated_cost': '$120-300',
            'technical_details': 'Current sensor failure'
        },
        {
            'error_code': '58',
            'error_name': 'Output Voltage Too Low',
            'description': 'Output voltage is too low',
            'severity': 'High',
            'solution': 'Check battery voltage. Reduce load if too high. Verify output voltage settings. Restart inverter.',
            'estimated_cost': '$60-180',
            'technical_details': 'Output under-voltage protection'
        },
        {
            'error_code': 'W01',
            'error_name': 'Warning: Fan Locked (Inverter On)',
            'description': 'Fan is locked when inverter is on',
            'severity': 'Medium',
            'solution': 'Check fan operation. Clean or replace fan if necessary. Ensure proper ventilation.',
            'estimated_cost': '$40-100',
            'technical_details': 'Cooling fan warning'
        },
        {
            'error_code': 'W03',
            'error_name': 'Warning: Battery Over-Charged',
            'description': 'Battery is over-charged',
            'severity': 'Medium',
            'solution': 'Check charging settings. Verify battery type configuration. Adjust charge voltage limits.',
            'estimated_cost': '$50-120',
            'technical_details': 'Battery over-charge warning'
        },
        {
            'error_code': 'W04',
            'error_name': 'Warning: Low Battery',
            'description': 'Battery level is low',
            'severity': 'Low',
            'solution': 'Charge the battery. Check battery health. Monitor battery discharge patterns.',
            'estimated_cost': '$30-80',
            'technical_details': 'Low battery warning'
        },
        {
            'error_code': 'W07',
            'error_name': 'Warning: Overload',
            'description': 'System is overloaded',
            'severity': 'Medium',
            'solution': 'Reduce connected load. Check power consumption of appliances. Consider upgrading inverter capacity.',
            'estimated_cost': '$40-100',
            'technical_details': 'Overload warning'
        },
        {
            'error_code': 'W10',
            'error_name': 'Warning: Output Power Derating',
            'description': 'Output power is derated',
            'severity': 'Low',
            'solution': 'Check ambient temperature. Ensure proper ventilation. Reduce load if necessary.',
            'estimated_cost': '$30-80',
            'technical_details': 'Power derating active'
        },
        {
            'error_code': 'W12',
            'error_name': 'Warning: Battery Voltage Too Low for PV Charging',
            'description': 'Battery voltage is too low to be charged by PV charger',
            'severity': 'Medium',
            'solution': 'Use AC charger to bring battery to minimum voltage. Check battery health.',
            'estimated_cost': '$40-100',
            'technical_details': 'PV charge voltage too low'
        },
        {
            'error_code': 'W13',
            'error_name': 'Warning: High Loss on PV Charger Voltage',
            'description': 'High voltage loss on PV charger',
            'severity': 'Medium',
            'solution': 'Check PV cable connections. Verify PV cable sizing. Check for damaged cables.',
            'estimated_cost': '$60-180',
            'technical_details': 'PV charger voltage drop'
        },
        {
            'error_code': 'W14',
            'error_name': 'Warning: PV Charger Stops Due to Overload',
            'description': 'PV charger stops due to overload',
            'severity': 'Medium',
            'solution': 'Reduce PV array size. Check PV charger specifications. Verify PV configuration.',
            'estimated_cost': '$80-200',
            'technical_details': 'PV charger overload protection'
        },
    ]
}


# ==========================
# Database Population
# ==========================

def populate_error_catalog(db_path='data/electro_fahes.db'):
    """Populate the error catalog with data from ERROR_CATALOGS dictionary"""
    conn = sqlite3.connect(db_path)
    
    total_inserted = 0
    
    for company, errors in ERROR_CATALOGS.items():
        if not errors:  # Skip empty companies
            continue
            
        for error in errors:
            try:
                conn.execute("""
                    INSERT OR REPLACE INTO error_catalog 
                    (company, error_code, error_name, description, severity, solution, estimated_cost, technical_details)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    company,
                    error['error_code'],
                    error['error_name'],
                    error['description'],
                    error['severity'],
                    error['solution'],
                    error['estimated_cost'],
                    error['technical_details']
                ))
                total_inserted += 1
            except Exception as e:
                print(f"Error inserting {company} - {error.get('error_code', 'unknown')}: {e}")
    
    conn.commit()
    conn.close()
    print(f"✓ Error catalog populated with {total_inserted} entries")


# ==========================
# Query Functions
# ==========================

def get_error_details(company: str, error_code: str, db_path='data/electro_fahes.db') -> Optional[Dict]:
    """
    Retrieve error details from catalog
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    
    result = conn.execute("""
        SELECT * FROM error_catalog 
        WHERE LOWER(company) = LOWER(?) AND error_code = ?
    """, (company, error_code)).fetchone()
    
    conn.close()