# Bill-Buddy

Bill-Buddy is a comprehensive desktop billing and inventory management application designed for small to medium-sized businesses. Built with Python and CustomTkinter, it provides a user-friendly graphical interface for managing sales, purchases, customers, and inventory, complete with professional invoice generation and financial reporting.

## Key Features

*   **Multi-Firm Support**: Create and manage multiple business profiles, each with its own separate database, configuration, and invoice directory.
*   **Dashboard Analytics**: An enterprise-grade dashboard provides a real-time overview of your business with key metrics like Total Revenue, Receivables, Payables, and a monthly sales performance chart.
*   **Professional Invoice Generation**: Create and print detailed A4 invoices with support for multiple items, GST, dispatch details, broker information, and custom firm logos. The PDF engine generates a modern, professionally styled document.
*   **Sales & Purchase Ledgers**: Maintain detailed, scrollable ledgers for all sales and purchase transactions.
*   **Entity Management**: Manage comprehensive directories for Buyers (Parties) and Brokers, including contact details and GSTIN.
*   **Broker Bill Tracking**: A dedicated module for tracking brokerage payouts for each sale, with status toggles for cleared and pending payments.
*   **Inventory Master**: Keep a master list of all products, including HSN codes, brands, and standard bag capacity for quick entry.
*   **Data Export**: Export sales or purchase ledgers to an Excel spreadsheet with a single click.
*   **Direct-to-Printer**: Send generated PDF invoices directly to the default system printer for immediate physical copies.

## Technology Stack

*   **GUI Framework**: [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)
*   **Database**: SQLite3
*   **PDF Generation**: [ReportLab](https://www.reportlab.com/)
*   **Excel Export**: [Pandas](https://pandas.pydata.org/) & [OpenPyXL](https://openpyxl.readthedocs.io/en/stable/)
*   **Data Visualization**: [Matplotlib](https://matplotlib.org/)
*   **Language**: Python 3

## Getting Started

To run Bill-Buddy on your local machine, follow these steps.

### Prerequisites

*   Python 3.8 or higher

### Installation

1.  **Clone the repository:**
    ```sh
    git clone https://github.com/shouryasethiya/Bill-Buddy.git
    ```

2.  **Navigate to the project directory:**
    ```sh
    cd Bill-Buddy
    ```

3.  **Install the required dependencies:**
    ```sh
    pip install -r requirements.txt
    ```

4.  **Run the application:**
    ```sh
    python main.py
    ```

## Usage

1.  On the first launch, you will be prompted to create a new firm profile by navigating to the "Create New Firm" tab. Fill in the required details for your business.
2.  Once a firm is created, select it from the "Select Existing Firm" tab to launch the main dashboard.
3.  Use the expandable sidebar on the left to navigate between different modules:
    *   **Home**: View the main dashboard with financial summaries and charts.
    *   **Sales**: Create a "New Sale Invoice" or view all "Sale Invoices".
    *   **Brokers**: Manage your list of brokers or view the "Broker Bills" ledger.
    *   **Items**: View and manage your master product inventory.
    *   **Purchasing**: Log new purchases and view the purchase ledger.
    *   **Firm Settings**: Update your firm's details, contact information, and logo.
4.  Generated invoices are saved as PDFs in the `Firms/<Your_Firm_Name>/Daily_Sales_Invoices/` directory.

## Project Structure

```
└── Bill-Buddy/
    ├── main.py                    # Main application entry point
    ├── requirements.txt           # Project dependencies
    ├── core/
    │   ├── config.py              # Path configurations
    │   ├── database.py            # SQLite database engine and schema
    │   └── firm_manager.py        # Handles creation and management of firm profiles
    ├── services/
    │   ├── excel_engine.py        # Logic for exporting data to Excel
    │   └── pdf_engine.py          # Engine for generating A4 sales invoices
    └── ui/
        ├── landing.py             # Initial screen for firm selection/creation
        ├── dashboard.py           # Main application window with sidebar navigation
        ├── dashboard_summary.py   # The main analytics and KPI dashboard view
        ├── billing_form.py        # Form for creating new sales invoices
        ├── sheets_view.py         # Generic ledger view for sales, purchases, etc.
        ├── entities_view.py       # View for managing buyers and brokers
        ├── broker_bills_view.py   # Specialized view for tracking broker payments
        ├── item_management.py     # UI for managing the master item list
        ├── firm_settings.py       # UI for editing the current firm's profile
        └── components.py          # Reusable UI components




## Created By **Shourya Sethiya**
