# From Brian Paisley

# https://github.cirrus.com/bpaisley/sandbox/blob/main/svparser/notes/rtl_model.py

# Return Data Structure for SV Parser

from typing import Literal

from pydantic import BaseModel

# === Future Support ===
# Subsequent releases should support more advanced syntax such as interfaces - exact list TBD.
# Subsequent releases should support comments on relevant dataclasses.
# Subsequent releases should support source path attribute on relevant classes.
# Subsequent releases should support text attributes on all classes with info on source text content and position.


RtlDataType = Literal[
    'logic',
    'wire',
    'reg',
    'bit',
    'byte',
    'shortint',
    'int',
    'integer',
    'longint',
    'shortreal',
    'real',
    'realtime',
    'time',
    'string',
]


# Sign qualifier covers explicit signedness as well as unspecified/default cases.
SignQualifier = Literal['signed', 'unsigned', 'unspecified']


# === Range ===
RangeOperator = Literal[':', '+:', '-:']


class Range(BaseModel):
    lhs: str
    rhs: str
    operator: RangeOperator


# === Module Parameter ===
class Parameter(BaseModel):
    parameter_scope: Literal['local', 'global']
    data_type: RtlDataType
    signedness: SignQualifier
    packed_dimensions: list[Range]
    name: str
    unpacked_dimensions: list[Range]
    default_value: str


# === Module Port ===
class Port(BaseModel):
    direction: Literal['input', 'output', 'inout']
    data_type: RtlDataType
    signedness: SignQualifier
    packed_dimensions: list[Range]
    name: str
    unpacked_dimensions: list[Range]


# === Module Instance ===
class Instance(BaseModel):
    module: str
    name: str
    parameter_overrides: dict[str, str]
    port_connections: dict[str, str]


# === Module Assign ===
class Assign(BaseModel):
    output: str
    inputs: list[str]
    expression: str


# === Module ===
class Module(BaseModel):
    name: str
    parameters: list[Parameter]
    ports: list[Port]
    instances: list[Instance]
    assigns: list[Assign]