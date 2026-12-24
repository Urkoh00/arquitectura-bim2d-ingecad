# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: wall tools; conserva las operaciones y el único paso de Deshacer.
from __future__ import annotations
import copy
import math
from core.commands import DeferredCommand
from .transactions import SafeArchitecturalCommand as CompositeCommand
from tools.base import Tool
from .architectural import metadata
from .architectural_v10 import EditArchitecturalCommand, conservar_declarados, create_wall, edit_opening, _find_openings
from .geom import curved_drafting as CD
from .geom import drafting as D
from .tools_v10 import MuroTool as _MuroV10
from .incidencias_ejecucion import primero
from .wall_operaciones import (
    walls_in, wall_from_pick, refuse_curved, line_of, _dist_seg, spec_of, sub_wall, specs_in, reshape_wall, apply, _document,
)
from .esquemas_modelo import propiedades_clonado_muro as _props
from .incidencias_ejecucion import ERRORES_ORDEN
from .muros_division import (DivideMuroTool)
from .muros_edicion import (BorraTramoTool, ParteMuroTool, UnirMuroTool)
from .muros_extremos import (EstiraMuroTool, PivotaMuroTool)
from .muros_paralelos import (MuroParaleloTool)
from .muros_recintos import (RecintoTool)
from .muros_trazado import (MuroCarasTool)

from .muros_interaccion import (
    FACE_TOL,
    WallTypeChoice,
    _typed_thickness,
)

from .validacion_muros import (
    MAX_THICKNESS,
    MIN_THICKNESS,
    read_thickness,
    _fmt_num,
    _is_tab_value,
    _is_thickness,
    _is_number_text,
)

from .muros_trazado import (
    MuroCarasTool,
)

from .muros_defensas import (
    DefensaTool,
    ParticionVirtualTool,
)

from .muros_paralelos import (
    _max_paralelos,
    parallel_wall_lines,
    MuroParaleloTool,
)

from .muros_extremos import (
    _EndTool,
    EstiraMuroTool,
    PivotaMuroTool,
)

from .muros_edicion import (
    _EPS,
    _wall_frame,
    _rehost,
    _openings_of,
    split_wall,
    crossing_params,
    BorraTramoTool,
    ParteMuroTool,
    _exigir_mismas_propiedades,
    UnirMuroTool,
)

from .muros_division import (
    DivideMuroTool,
)

from .muros_recintos import (
    SPACE_LAYER,
    create_space,
    RecintoTool,
)


TOOLS = (MuroCarasTool, MuroParaleloTool, EstiraMuroTool, PivotaMuroTool)


TOOLS = TOOLS + (RecintoTool, DivideMuroTool, BorraTramoTool, ParteMuroTool, UnirMuroTool)

__all__ = ['CD', 'FACE_TOL', 'MAX_THICKNESS', 'MIN_THICKNESS', 'SPACE_LAYER', 'TOOLS', '_EPS', 'BorraTramoTool', 'CompositeCommand', 'D', 'DefensaTool', 'DeferredCommand', 'DivideMuroTool', 'EditArchitecturalCommand', 'EstiraMuroTool', 'MuroCarasTool', 'MuroParaleloTool', 'ParteMuroTool', 'ParticionVirtualTool', 'PivotaMuroTool', 'RecintoTool', 'Tool', 'UnirMuroTool', 'WallTypeChoice', '_EndTool', '_MuroV10', '_dist_seg', '_document', '_find_openings', '_fmt_num', '_is_number_text', '_is_tab_value', '_is_thickness', '_openings_of', '_props', '_rehost', '_typed_thickness', '_wall_frame', 'apply', 'copy', 'create_space', 'create_wall', 'crossing_params', 'edit_opening', 'line_of', 'math', 'metadata', 'read_thickness', 'refuse_curved', 'reshape_wall', 'spec_of', 'specs_in', 'split_wall', 'sub_wall', 'wall_from_pick', 'walls_in']
