from abc import ABC, abstractmethod
from ..config import REPORT_FILE_PATH, Config as cfg
from ..utility.logger import get_logger
# Logger for the report module
logger = get_logger(__name__)

"""
Report class that provides a base class for all report types.
"""
class Report(ABC):

    @abstractmethod
    def generate_pdf_report(self, data: list) -> bytes:
        """
        Abstract method that must be implemented
        by all report types.
        """
        pass

    def get_phase_meaning(self, phase_code: str) -> str:
        """
        Convert a phase code to its full meaning.
        Returns the phase code itself if no mapping found.
        """
        if not phase_code:
            return ""
        normalized_phase_code = phase_code.strip().upper()
        return cfg.PHASE_MEANING_MAPPING.get(normalized_phase_code, phase_code.strip())

    def write_report_to_file(self, pdf_binary: bytes) -> None:
        """
        Writes the generated PDF to a file.
        """

        try:
            with open(REPORT_FILE_PATH, "wb") as file:
                file.write(pdf_binary)

            logger.info("Report saved to %s", REPORT_FILE_PATH)

        except Exception as error:
            logger.error("Error writing report: %s", error)
            raise