# Copyright 2022 The Ip2Region Authors. All rights reserved.
# Use of this source code is governed by a Apache2.0-style
# license that can be found in the LICENSE file.

# 内置的 xdb 查询实现（IPv4 / IPv6），来源：
# https://github.com/lionsoul2014/ip2region/tree/master/binding/python
from .searcher import Searcher, new_with_buffer, new_with_file_only, new_with_vector_index
from .util import IPv4, IPv6, Version

__all__ = [
    "Searcher",
    "new_with_buffer",
    "new_with_file_only",
    "new_with_vector_index",
    "IPv4",
    "IPv6",
    "Version",
]
