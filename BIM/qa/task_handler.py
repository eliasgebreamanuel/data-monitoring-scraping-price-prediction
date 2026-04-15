"""
TaskHandler: runs 4 subtasks in parallel and combines their responses.
"""

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = logging.getLogger(__name__)

from ..utility.getters import BIMGetters
from ..config import Config

from .blocker import *
from .major import *
from .minor import *
from .warning import *

class TaskHandlerError(Exception):
    """Raised when the task handler fails critically."""

    pass


class TaskHandler:
    """
    Runs a main workflow that starts 4 subtasks simultaneously,
    collects their placeholder responses, and outputs one combined result.
    """

    def __init__(self, ifc_model_path: str | None = None):
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "__init__",
            {"ifc_model_path": ifc_model_path},
        )
        try:
            self.ifc_model_path = ifc_model_path or ""
            self._subtasks = [
                self._run_blocker_checks,
                self._run_major_check,
                self._run_minor_checks,
                self._run_warning_checks,
            ]
        except Exception as e:
            logger.exception("%s.%s failed: %s", self.__class__.__name__, "__init__", e)
            raise

    def _run_blocker_checks(self) -> dict:
        """Run blocker checks: placeholder response."""
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_run_blocker_checks", {})
        try:
            ifc_model = BIMGetters.load_ifc_model(self.ifc_model_path)
            bim_getters = BIMGetters(ifc_model)
            elements = bim_getters.list_elements_and_print_names() or []

            blocker_categorization_checker = BlockerCategorizationChecks(
                bim_getters=bim_getters,
                ifc_model_path=self.ifc_model_path,
                elements_with_properties=elements,
            )
            categorization_qa_checks_response = blocker_categorization_checker.run_checklist()
            
            geometry_dimensionality_checker = BlockerGeometryDimensionalityChecks(
                bim_getters=bim_getters,
                ifc_model_path=self.ifc_model_path,
                elements_with_properties=elements,
            )
            geometry_dimensionality_qa_checks = geometry_dimensionality_checker.run_checklist()

            quantity_computability_checker = BlockerQuantityComputabilityChecks(
                bim_getters=bim_getters,
                ifc_model_path=self.ifc_model_path,
                elements_with_properties=elements,
            )
            quantity_computability_qa_checks = quantity_computability_checker.run_checklist()

            blocker_qa_checks_response = {
                "Blocker Checks": {
                    "categorization_qa_checks": categorization_qa_checks_response,
                    "geometry_dimensionality_qa_checks": geometry_dimensionality_qa_checks,
                    "quantity_computability_qa_checks": quantity_computability_qa_checks,
                }
            }
            
            return blocker_qa_checks_response
        except Exception as e:
            logger.exception("Blocker checks failed: %s", e)
            return None

    def _run_major_check(self) -> dict:
        """Run major check: placeholder response."""
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_run_major_check", {})
        try:
            ifc_model = BIMGetters.load_ifc_model(self.ifc_model_path)
            bim_getters = BIMGetters(ifc_model)

            major_model_identity_checks = MajorModelIdentityChecks(
                bim_getters=bim_getters,
                ifc_model_path=self.ifc_model_path,
            )
            model_identity_qa_checks = major_model_identity_checks.run_checklist()

            major_quantity_computability_checks = MajorQuantityComputabilityChecks(
                bim_getters=bim_getters,
                ifc_model_path=self.ifc_model_path,
            )
            quantity_computability_qa_checks = major_quantity_computability_checks.run_checklist()

            major_qa_checks_response = {
                "Major Checks": {
                    "model_identity_qa_checks": model_identity_qa_checks,
                    "quantity_computability_qa_checks": quantity_computability_qa_checks,
                }
            }

            return major_qa_checks_response
        except Exception as e:
            logger.exception("Major check failed: %s", e)
            return None

    def _run_minor_checks(self) -> dict:
        """Run minor checks: placeholder response."""
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_run_minor_checks", {})
        try:
            ifc_model = BIMGetters.load_ifc_model(self.ifc_model_path)
            bim_getters = BIMGetters(ifc_model)

            minor_model_identity_checks = MinorModelIdentityChecks(
                bim_getters=bim_getters,
                ifc_model_path=self.ifc_model_path,
            )
            model_identity_qa_checks = minor_model_identity_checks.run_checklist()

            minor_categorization_checks = MinorCategorizationChecks(
                bim_getters=bim_getters,
                ifc_model_path=self.ifc_model_path,
            )
            categorization_qa_checks = minor_categorization_checks.run_checklist()

            minor_qa_checks_response = {
                "Minor Checks": {
                    "model_identity_qa_checks": model_identity_qa_checks,
                    "categorization_qa_checks": categorization_qa_checks,
                }
            }
            return minor_qa_checks_response
        except Exception as e:
            logger.exception("Minor checks failed: %s", e)
            return None
    def _run_warning_checks(self) -> dict:
        """Run warning checks: placeholder response."""
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_run_warning_checks", {})
        try:
            ifc_model = BIMGetters.load_ifc_model(self.ifc_model_path)
            bim_getters = BIMGetters(ifc_model)
            elements = bim_getters.list_elements_and_print_names() or []

            warning_model_identity_checks = WarningModelIdentityChecks(
                bim_getters=bim_getters,
                ifc_model_path=self.ifc_model_path,
                elements_with_properties=elements,
            )
            model_identity_qa_checks = warning_model_identity_checks.run_checklist()

            warning_categorization_checks = WarningCategorizationChecks(
                bim_getters=bim_getters,
                ifc_model_path=self.ifc_model_path,
                elements_with_properties=elements,
            )
            categorization_qa_checks = warning_categorization_checks.run_checklist()

            warning_qa_checks_response = {
                "Warning Checks": {
                    "model_identity_qa_checks": model_identity_qa_checks,
                    "categorization_qa_checks": categorization_qa_checks,
                }
            }
            return warning_qa_checks_response
        except Exception as e:
            logger.exception("Warning checks failed: %s", e)
            return None

    def run(self) -> dict:
        """
        Main entry: start 4 subtasks in parallel, combine responses, and return.
        """
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "run", {})
        responses: list[dict] = []
        errors: list[str] = []

        try:
            with ThreadPoolExecutor(max_workers=len(self._subtasks)) as executor:
                future_to_index = {
                    executor.submit(fn): i for i, fn in enumerate(self._subtasks)
                }
                for future in as_completed(future_to_index):
                    idx = future_to_index[future]
                    try:
                        result = future.result()
                        if not isinstance(result, dict):
                            errors.append(
                                f"{self._subtasks[idx].__name__} returned invalid type: {type(result)}"
                            )
                            responses.append(
                                {
                                    Config.QA_TASK_RESPONSE_TASK_ID_KEY: idx + 1,
                                    Config.QA_TASK_RESPONSE_NAME_KEY: self._subtasks[idx].__name__, 
                                    Config.QA_TASK_RESPONSE_STATUS_KEY: Config.QA_TASK_STATUS_ERROR,
                                    Config.QA_TASK_RESPONSE_MESSAGE_KEY: Config.QA_TASK_INVALID_RESPONSE_MESSAGE,
                                }
                            )
                        else:
                            responses.append(result)
                    except Exception as e:
                        logger.exception("%s raised: %s", self._subtasks[idx].__name__, e)
                        errors.append(f"{self._subtasks[idx].__name__}: {e!s}")
                        responses.append(
                            {
                                Config.QA_TASK_RESPONSE_TASK_ID_KEY: idx + 1,
                                Config.QA_TASK_RESPONSE_NAME_KEY: self._subtasks[idx].__name__,
                                Config.QA_TASK_RESPONSE_STATUS_KEY: Config.QA_TASK_STATUS_ERROR,
                                Config.QA_TASK_RESPONSE_MESSAGE_KEY: str(e),
                            }
                        )
        except Exception as e:
            logger.exception("TaskHandler executor failed: %s", e)
            raise TaskHandlerError(f"Executor failed: {e}") from e

        responses.sort(key=lambda r: r.get(Config.QA_TASK_RESPONSE_TASK_ID_KEY, 0))

        combined = []
        for response in responses:
            combined.append(response)
        return combined

    def run_and_print(self) -> None:
        """Run the workflow and print the single combined output."""
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "run_and_print", {})
        try:
            result = self.run()
            return result
        except TaskHandlerError as e:
            logger.error("TaskHandler failed: %s", e)
            return {
                Config.QA_TASK_RESPONSE_STATUS_KEY: Config.QA_TASK_STATUS_ERROR,
                Config.QA_TASK_RESPONSE_MESSAGE_KEY: str(e),
            }
        except Exception as e:
            logger.exception("Unexpected error in run_and_print: %s", e)
            return {
                Config.QA_TASK_RESPONSE_STATUS_KEY: Config.QA_TASK_STATUS_ERROR,
                Config.QA_TASK_RESPONSE_MESSAGE_KEY: str(e),
            }
