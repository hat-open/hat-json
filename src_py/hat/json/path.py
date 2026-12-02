"""JSON Path"""

from collections.abc import Callable
import itertools
import typing

from hat import util
from hat.json.data import Data, flatten


Path: typing.TypeAlias = int | str | typing.List['Path']
"""JSON Path"""


def get(data: Data,
        path: Path,
        default: Data | None = None
        ) -> Data:
    """Get data element referenced by path

    Example::

        data = {'a': [1, 2, [3, 4]]}
        path = ['a', 2, 0]
        assert get(data, path) == 3

        data = [1, 2, 3]
        assert get(data, 0) == 1
        assert get(data, 5) is None
        assert get(data, 5, default=123) == 123

    """
    for i in flatten(path):
        if not _contains(data, i):
            return default

        data = data[i]

    return data


def set_(data: Data,
         path: Path,
         value: Data
         ) -> Data:
    """Create new data by setting data path element value

    Example::

        data = [1, {'a': 2, 'b': 3}, 4]
        path = [1, 'b']
        result = set_(data, path, 5)
        assert result == [1, {'a': 2, 'b': 5}, 4]
        assert result is not data

        data = [1, 2, 3]
        result = set_(data, 4, 4)
        assert result == [1, 2, 3, None, 4]

    """
    parents = []

    for i in flatten(path):
        parents.append((data, i))
        data = data[i] if _contains(data, i) else None

    for parent, i in reversed(parents):
        value = _set(parent, i, value)

    return value


def remove(data: Data,
           path: Path
           ) -> Data:
    """Create new data by removing part of data referenced by path

    Example::

        data = [1, {'a': 2, 'b': 3}, 4]
        path = [1, 'b']
        result = remove(data, path)
        assert result == [1, {'a': 2}, 4]
        assert result is not data

        data = [1, 2, 3]
        result = remove(data, 4)
        assert result == [1, 2, 3]

    """
    parents = []
    child = data

    for i in flatten(path):
        if not _contains(child, i):
            return data

        parents.append((child, i))
        child = child[i]

    if not parents:
        return

    parent, i = parents.pop()
    result = dict(parent) if isinstance(parent, dict) else list(parent)
    del result[i]

    for parent, i in reversed(parents):
        result = _set(parent, i, result)

    return result


class Storage:
    """JSON data storage

    Helper class representing observable JSON data state manipulated with
    path based get/set/remove functions.

    """

    def __init__(self, data: Data = None):
        self._data = data
        self._change_cbs = util.CallbackRegistry()

    @property
    def data(self) -> Data:
        """Data"""
        return self._data

    def register_change_cb(self,
                           cb: Callable[[Data], None]
                           ) -> util.RegisterCallbackHandle:
        """Register data change callback"""
        return self._change_cbs.register(cb)

    def get(self, path: Path, default: Data | None = None) -> Data:
        """Get data"""
        return get(self._data, path, default)

    def set(self, path: Path, value: Data):
        """Set data"""
        self._data = set_(self._data, path, value)
        self._change_cbs.notify(self._data)

    def remove(self, path: Path):
        """Remove data"""
        self._data = remove(self._data, path)
        self._change_cbs.notify(self._data)


def _contains(data: Data, key: str | int) -> bool:
    if isinstance(key, str):
        return isinstance(data, dict) and key in data

    if isinstance(key, int) and not isinstance(key, bool):
        return isinstance(data, list) and -len(data) <= key < len(data)

    raise TypeError('invalid key type')


def _set(data: Data, key: str | int, value: Data) -> Data:
    if isinstance(key, str):
        data = dict(data) if isinstance(data, dict) else {}

    elif isinstance(key, int) and not isinstance(key, bool):
        data = list(data) if isinstance(data, list) else []

        if key >= len(data):
            data.extend(itertools.repeat(None, key - len(data) + 1))

        elif key < -len(data):
            data[:0] = itertools.repeat(None, -key - len(data))

    else:
        raise TypeError('invalid key type')

    data[key] = value
    return data
