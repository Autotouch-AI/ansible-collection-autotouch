# -*- coding: utf-8 -*-

from __future__ import absolute_import, division, print_function

__metaclass__ = type

import os
import sys
import types


def _ensure_collection_importable():
    """Register ansible_collections.nicolonic.outbound when running pytest from repo root."""
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

    if "ansible_collections" not in sys.modules:
        pkg = types.ModuleType("ansible_collections")
        pkg.__path__ = []
        sys.modules["ansible_collections"] = pkg

    if "ansible_collections.nicolonic" not in sys.modules:
        ns_pkg = types.ModuleType("ansible_collections.nicolonic")
        ns_pkg.__path__ = []
        sys.modules["ansible_collections.nicolonic"] = ns_pkg
        setattr(sys.modules["ansible_collections"], "nicolonic", ns_pkg)

    if "ansible_collections.nicolonic.outbound" not in sys.modules:
        col_pkg = types.ModuleType("ansible_collections.nicolonic.outbound")
        col_pkg.__path__ = [repo_root]
        sys.modules["ansible_collections.nicolonic.outbound"] = col_pkg
        setattr(sys.modules["ansible_collections.nicolonic"], "outbound", col_pkg)


_ensure_collection_importable()
