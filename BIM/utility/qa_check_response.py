from dataclasses import dataclass
from typing import Optional

@dataclass
class QACheckResponse:

    @classmethod
    def success(cls, severity: str, data: list, issue_type: str, category: str):
        return {
            "is_successful" : True,
            "data" : [], # element_id, element_name, global_id
            "severity" : severity,
            "category" : category,
            "issue_type" : issue_type,
        }

    @classmethod
    def failure(cls, severity: str, data: list, issue_type: str, category: str):
        return {
            "is_successful": False,
            "severity": severity,
            "data": data, # element_id, element_name, global_id
            "issue_type": issue_type,
            "category": category
        }


# specific data

# 1. element_id
# 2. element_name
# 3. global_id