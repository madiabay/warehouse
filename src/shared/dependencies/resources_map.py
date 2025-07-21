from enum import Enum


class AvailableScopesEnum(str, Enum):
    READ = "read"
    CREATE = "create"
    DELETE = "delete"
    UPDATE = "update"


class AvailableResourcesEnum(str, Enum):
    ANALYTICS_MODULE = "analytics_module"
    DIAGRAMS = "diagrams"
