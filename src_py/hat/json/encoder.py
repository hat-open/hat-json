"""JSON Data encoder/decoder"""

from collections.abc import Iterable
import enum
import io
import json
import pathlib
import sys
import typing

import tomli_w
import yaml

if sys.version_info[:2] >= (3, 11):
    import tomllib as toml
else:
    import tomli as toml

from hat.json.data import Data


_yaml_dumper = (yaml.CSafeDumper if hasattr(yaml, 'CSafeDumper')
                else yaml.SafeDumper)

_yaml_loader = (yaml.CSafeLoader if hasattr(yaml, 'CSafeLoader')
                else yaml.SafeLoader)


class Format(enum.Enum):
    """Encoding format"""
    JSON = 'json'
    YAML = 'yaml'
    TOML = 'toml'


def encode(data: Data,
           format: Format = Format.JSON,
           indent: int | None = None,
           sort_keys: bool = False
           ) -> str:
    """Encode JSON data.

    In case of TOML format, data must be JSON Object.

    In case of TOML format, `indent` is ignored.

    In case of TOML format, `sort_keys` is ignored.

    Args:
        data: JSON data
        format: encoding format
        indent: indentation size
        sort_keys: sort object keys

    """
    if format == Format.JSON:
        return json.dumps(data,
                          indent=indent,
                          sort_keys=sort_keys,
                          allow_nan=False)

    if format == Format.YAML:
        return str(yaml.dump(data,
                             Dumper=_yaml_dumper,
                             indent=indent,
                             sort_keys=sort_keys))

    if format == Format.TOML:
        return tomli_w.dumps(data)

    raise ValueError('unsupported format')


def decode(data_str: str,
           format: Format = Format.JSON
           ) -> Data:
    """Decode JSON data.

    Args:
        data_str: encoded JSON data
        format: encoding format

    """
    if format == Format.JSON:
        return json.loads(data_str)

    if format == Format.YAML:
        return yaml.load(io.StringIO(data_str), Loader=_yaml_loader)

    if format == Format.TOML:
        return toml.loads(data_str)

    raise ValueError('unsupported format')


def get_file_format(path: pathlib.PurePath) -> Format:
    """Detect file format based on path suffix"""
    if path.suffix == '.json':
        return Format.JSON

    if path.suffix in ('.yaml', '.yml'):
        return Format.YAML

    if path.suffix == '.toml':
        return Format.TOML

    raise ValueError('can not determine format from path suffix')


def encode_file(data: Data,
                path: pathlib.PurePath,
                format: Format | None = None,
                indent: int | None = 4,
                sort_keys: bool = False):
    """Encode JSON data to file.

    If `format` is ``None``, encoding format is derived from path suffix.

    In case of TOML format, data must be JSON Object.

    In case of TOML format, `indent` is ignored.

    In case of TOML format, `sort_keys` is ignored.

    Args:
        data: JSON data
        path: file path
        format: encoding format
        indent: indentation size
        sort_keys: sort object keys

    """
    if format is None:
        format = get_file_format(path)

    mode = 'w' if format != Format.TOML else 'wb'
    encoding = 'utf-8' if format != Format.TOML else None

    with open(path, mode, encoding=encoding) as f:
        encode_stream(data=data,
                      stream=f,
                      format=format,
                      indent=indent,
                      sort_keys=sort_keys)


def decode_file(path: pathlib.PurePath,
                format: Format | None = None
                ) -> Data:
    """Decode JSON data from file.

    If `format` is ``None``, encoding format is derived from path suffix.

    Args:
        path: file path
        format: encoding format

    """
    if format is None:
        format = get_file_format(path)

    mode = 'r' if format != Format.TOML else 'rb'
    encoding = 'utf-8' if format != Format.TOML else None

    with open(path, mode, encoding=encoding) as f:
        return decode_stream(f, format)


def encode_stream(data: Data,
                  stream: typing.TextIO | typing.BinaryIO,
                  format: Format = Format.JSON,
                  indent: int | None = 4,
                  sort_keys: bool = False):
    """Encode JSON data to stream.

    In case of TOML format, data must be JSON Object.

    In case of TOML format, `stream` should be `BinaryIO`. For
    other formats, `TextIO` is expected.

    In case of TOML format, `indent` is ignored.

    In case of TOML format, `sort_keys` is ignored.

    Args:
        data: JSON data
        stream: output stream
        format: encoding format
        indent: indentation size
        sort_keys: sort object keys

    """
    if format == Format.JSON:
        json.dump(data, stream,
                  indent=indent,
                  sort_keys=sort_keys,
                  allow_nan=False)

    elif format == Format.YAML:
        yaml.dump(data, stream,
                  Dumper=_yaml_dumper,
                  indent=indent,
                  sort_keys=sort_keys,
                  explicit_start=True,
                  explicit_end=True)

    elif format == Format.TOML:
        tomli_w.dump(data, stream)

    else:
        raise ValueError('unsupported format')


def decode_stream(stream: typing.TextIO | typing.BinaryIO,
                  format: Format = Format.JSON
                  ) -> Data:
    """Decode JSON data from stream.

    In case of TOML format, `stream` should be `BinaryIO`. For
    other formats, `TextIO` is expected.

    Args:
        stream: input stream
        format: encoding format

    """
    if format == Format.JSON:
        return json.load(stream)

    if format == Format.YAML:
        return yaml.load(stream, Loader=_yaml_loader)

    if format == Format.TOML:
        return toml.load(stream)

    raise ValueError('unsupported format')


def read_conf(path: pathlib.Path | None,
              default_path: pathlib.Path | None = None,
              default_suffixes: Iterable[str] = ('.yaml', '.yml', '.toml',
                                                 '.json'),
              stdio_path: pathlib.Path | None = pathlib.Path('-')
              ) -> Data:
    """Read configuration formatted as JSON data"""
    if stdio_path and path == stdio_path:
        return decode_stream(sys.stdin)

    if path:
        return decode_file(path)

    if not default_path:
        raise Exception('invalid configuration path')

    for suffix in default_suffixes:
        path = default_path.with_suffix(suffix)
        if path.exists():
            return decode_file(path)

    raise Exception('configuration not found')
