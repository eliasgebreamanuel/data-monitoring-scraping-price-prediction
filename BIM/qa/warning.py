from ..utility.getters import BIMGetters
from ..config import Config
import re
from ..utility.qa_check_response import QACheckResponse
from ..utility.logger import get_logger


logger = get_logger(__name__)

class WarningChecks:
    def __init__(self, bim_getters=None, ifc_model_path: str | None = None, elements_with_properties: list | None = None):
        logger.info(
            "%s.%s called with args=%s",
            self.__class__.__name__,
            "__init__",
            {
                "ifc_model_path": ifc_model_path,
                "has_bim_getters": bim_getters is not None,
                "elements_with_properties_type": type(elements_with_properties).__name__,
            },
        )
        try:
            self.ifc_model_path = ifc_model_path or ""
            self.bim_getters = bim_getters
            if self.bim_getters is not None:
                self.ifc_model = self.bim_getters.IFC_MODEL
            else:
                self.ifc_model = BIMGetters.load_ifc_model(self.ifc_model_path)
                self.bim_getters = BIMGetters(self.ifc_model)

            if isinstance(elements_with_properties, list):
                self.elements = elements_with_properties
            else:
                self.elements = self.bim_getters.list_elements_and_print_names() or []
        except Exception as e:
            logger.exception("%s.%s failed: %s", self.__class__.__name__, "__init__", e)
            raise

class WarningModelIdentityChecks(WarningChecks):
    def run_checklist(self):
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "run_checklist", {})
        try:
            warning_qa_checks_response = []
            warning_qa_checks_response.append(self._is_file_name_compliant())
            warning_qa_checks_response.append(self._is_version_compliant())
            return warning_qa_checks_response
        except Exception as e:
            logger.exception("%s.%s failed: %s", self.__class__.__name__, "run_checklist", e)
            return [
                QACheckResponse.failure(
                    Config.WARNING,
                    [],
                    QACheckResponse.exception_issue("run_checklist", e),
                    None,
                )
            ]

    def _is_file_name_compliant(self):
        # [phase][discipline][date]_v[version].ifc
        # [Project Id]_[Phase]_[Discipline]_[Date]_v[Version].ifc
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_is_file_name_compliant", {})
        try:
            file_name = self.ifc_model.header.file_name[0]  # e.g., ANR_CON_AR_20260225_v1.1.ifc
            parts = file_name.split(Config.BOQ_FILENAME_SEPARATOR)


            if len(parts) < 5:
                return QACheckResponse.failure(Config.WARNING, [], "File name does not have enough underscore-separated parts.", None)
            project_id = parts[0]
            phase = parts[1]
            
            discipline = parts[2]
            date = parts[3]
            
            version = parts[4]
            
            if not project_id:
                return QACheckResponse.failure(Config.WARNING, [], "Project ID is required.", None)

            if phase not in Config.IFC_PHASES:
                return QACheckResponse.failure(Config.WARNING, [], "Project phase is valid.", None)

            if discipline not in Config.IFC_DISCIPLINES:
                return QACheckResponse.failure(Config.WARNING, [], "Discipline is not valid.", None)

            if not date:
                return QACheckResponse.failure(Config.WARNING, [], "Date is required.", None)
                
            if not version:
                return QACheckResponse.failure(Config.WARNING, [], "Version is required.", None)

            return QACheckResponse.success(Config.WARNING, [], "File name is compliant.", None)
        except Exception as e:
            logger.exception("_is_file_name_compliant failed: %s", e)
            return QACheckResponse.failure(
                Config.WARNING,
                [],
                QACheckResponse.exception_issue("_is_file_name_compliant", e),
                None,
            )

    def _is_version_compliant(self):
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_is_version_compliant", {})
        try:
            parts = self.ifc_model.header.file_name[0].split(Config.BOQ_FILENAME_SEPARATOR)
            version = parts[-1].split(".")[0]

            # perform a regular expression check to see if the version follows the format v[number]
            if re.match(Config.VERSION_REGEX, version):
                return QACheckResponse.success(Config.WARNING, [], "Version is compliant.", None)
            else:
                return QACheckResponse.failure(Config.WARNING, [], "Version does not follow the format v[number]", None)
        except Exception as e:
            logger.exception("_is_version_compliant failed: %s", e)
            return QACheckResponse.failure(
                Config.WARNING,
                [],
                QACheckResponse.exception_issue("_is_version_compliant", e),
                None,
            )

class WarningCategorizationChecks(WarningChecks):
    def run_checklist(self):
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "run_checklist", {})
        try:
            warning_qa_checks_response = []
            warning_qa_checks_response.append(self._are_element_names_valid())
            return warning_qa_checks_response
        except Exception as e:
            logger.exception("%s.%s failed: %s", self.__class__.__name__, "run_checklist", e)
            return [
                QACheckResponse.failure(
                    Config.WARNING,
                    [],
                    QACheckResponse.exception_issue("run_checklist", e),
                    None,
                )
            ]

    def _are_element_names_valid(self):
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "_are_element_names_valid", {})
        try:
            invalid_elements = []
            for element in self.elements:
                # only check valid ifc classes
                if element['IFC Type'] not in Config.SUPPORTED_IFC_CLASSES or element['IFC Type'] in ['IfcCurtainWall','IfcDoor','IfcWindow', Config.IFC_CLASS_GRID]:
                    continue
                
                element_name = None
                parts = None

                try:
                    element_name = element['Name'].split(":")[1]
                    parts = element_name.split(Config.BOQ_FILENAME_SEPARATOR)
                except Exception as e:
                    invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                    continue


                if len(parts) != 4:
                    invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                    continue

                if parts[0] not in Config.IFC_DISCIPLINES:
                    invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                    continue

                if element['IFC Type'] in ['IfcWallStandardCase']:
                    # [Discipline]_[ location]_[material]_[dimension]
                    # location
                    if parts[1] not in Config.IFC_LOCATION:
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue

                    # material
                    if not parts[2]:
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue
                    
                    # dimension
                    if not parts[3]:
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue
                
                else:
                    # [Discipline]_[Element]_[Material]_[Dimension]
                    # Element
                    if not parts[1]:
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue

                    # Material
                    if not parts[2]:
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue
                    
                    # Dimension
                    if not parts[3]:
                        invalid_elements.append({"element_id": element['Element ID'], "element_name": element['Name'], "global_id": element['GlobalId']})
                        continue
            
            if len(invalid_elements) > 0:
                return QACheckResponse.failure(Config.WARNING, invalid_elements, "Element names are not valid", None)
            else:
                return QACheckResponse.success(Config.WARNING, [], "Element names are valid", None)
        except Exception as e:
            logger.exception("_are_element_names_valid failed: %s", e)
            return QACheckResponse.failure(
                Config.WARNING,
                [],
                QACheckResponse.exception_issue("_are_element_names_valid", e),
                None,
            )


class WarningGeometryDimensionalityChecks(WarningChecks):
    def run_checklist(self):
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "run_checklist", {})
        try:
            return []
        except Exception as e:
            logger.exception("%s.%s failed: %s", self.__class__.__name__, "run_checklist", e)
            return [
                QACheckResponse.failure(
                    Config.WARNING,
                    [],
                    QACheckResponse.exception_issue("run_checklist", e),
                    None,
                )
            ]

class WarningQuantityComputabilityChecks(WarningChecks):
    def run_checklist(self):
        logger.info("%s.%s called with args=%s", self.__class__.__name__, "run_checklist", {})
        try:
            return []
        except Exception as e:
            logger.exception("%s.%s failed: %s", self.__class__.__name__, "run_checklist", e)
            return [
                QACheckResponse.failure(
                    Config.WARNING,
                    [],
                    QACheckResponse.exception_issue("run_checklist", e),
                    None,
                )
            ]
