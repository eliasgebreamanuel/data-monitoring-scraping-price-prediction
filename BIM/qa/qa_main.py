from BIM.report.qa_report import QAReport
from .qa_report_data import data

"""
Runs the report generation process.
"""
def run_report_generation():

    report = QAReport()

    pdf_binary = report.generate_pdf_report(data)

    report.write_report_to_file(pdf_binary)

#Main entry of the program 
if __name__ == "__main__":
    run_report_generation()