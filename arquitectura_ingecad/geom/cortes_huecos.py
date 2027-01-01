# SPDX-License-Identifier: GPL-3.0-or-later
# Resumen: límites transversales del corte de un hueco, comunes a planta y sólidos.
import math

def cut_band(spec,rec):
    """Canonical transverse bounds shared by plan, solid and exchange."""
    if not rec.get('cabinet'):return spec.lo,spec.hi
    if spec.curved:raise ValueError('Armario: anfitrión curvo no admitido')
    if rec.get('cabinet_mode') == 'tabique':
        return spec.lo, spec.hi
    if rec.get('cabinet_mode')=='adosado':
        depth=float(rec.get('niche_depth',0))
        if not math.isfinite(depth)or depth<=.07:raise ValueError('Armario adosado: fondo mayor de 0,07 m')
        return (spec.hi,spec.hi+depth) if rec.get('side',1)>0 else (spec.lo-depth,spec.lo)
    depth=float(rec.get('niche_depth',0))
    if not math.isfinite(depth)or depth<=0 or depth>spec.thickness-.01:
        raise ValueError('El nicho debe conservar al menos 0,01 m de muro')
    return (spec.hi-depth,spec.hi)if rec.get('side',1)>0 else(spec.lo,spec.lo+depth)
