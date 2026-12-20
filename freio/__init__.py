"""Freio cooperativo Linux. Não interrompe chamadas já em andamento."""
from .estado import Bloqueado, Guard

__all__ = ['Bloqueado', 'Guard']
