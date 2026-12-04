from .nodes import NODE_CLASS_MAPPINGS as TEXT_PROCESSOR_NODES
from .nodes import NODE_DISPLAY_NAME_MAPPINGS as TEXT_PROCESSOR_DISPLAYS
from .nodes_cn import NODE_CLASS_MAPPINGS as CN_NODES
from .nodes_cn import NODE_DISPLAY_NAME_MAPPINGS as CN_DISPLAYS


# The English node stays first so graphs saved before the Chinese node existed
# keep loading the same class.
NODE_CLASS_MAPPINGS = {**TEXT_PROCESSOR_NODES, **CN_NODES}
NODE_DISPLAY_NAME_MAPPINGS = {**TEXT_PROCESSOR_DISPLAYS, **CN_DISPLAYS}

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
