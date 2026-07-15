"""
test_setting_repository.py

Tests for SettingRepository — value serialization and deserialization.

These tests don't require a database — they test the static
serialization methods.
"""

import pytest
from bot.repositories.setting_repository import SettingRepository


class TestValueSerialization:

    def test_serialize_string(self):
        value_str, value_type = SettingRepository._serialize_value('hello')
        assert value_str == 'hello'
        assert value_type == 'string'

    def test_serialize_int(self):
        value_str, value_type = SettingRepository._serialize_value(42)
        assert value_str == '42'
        assert value_type == 'int'

    def test_serialize_float(self):
        value_str, value_type = SettingRepository._serialize_value(3.14)
        assert value_str == '3.14'
        assert value_type == 'float'

    def test_serialize_bool_true(self):
        value_str, value_type = SettingRepository._serialize_value(True)
        assert value_str == 'true'
        assert value_type == 'bool'

    def test_serialize_bool_false(self):
        value_str, value_type = SettingRepository._serialize_value(False)
        assert value_str == 'false'
        assert value_type == 'bool'

    def test_serialize_dict(self):
        value_str, value_type = SettingRepository._serialize_value({'key': 'value'})
        assert value_type == 'json'
        assert '"key"' in value_str

    def test_serialize_list(self):
        value_str, value_type = SettingRepository._serialize_value([1, 2, 3])
        assert value_type == 'json'
        assert '1' in value_str


class TestValueParsing:

    def test_parse_string(self):
        result = SettingRepository._parse_value('hello', 'string')
        assert result == 'hello'

    def test_parse_int(self):
        result = SettingRepository._parse_value('42', 'int')
        assert result == 42

    def test_parse_int_invalid(self):
        result = SettingRepository._parse_value('not_a_number', 'int')
        assert result == 0  # Default on parse failure

    def test_parse_float(self):
        result = SettingRepository._parse_value('3.14', 'float')
        assert result == 3.14

    def test_parse_float_invalid(self):
        result = SettingRepository._parse_value('not_a_float', 'float')
        assert result == 0.0

    def test_parse_bool_true(self):
        for val in ('true', 'True', 'TRUE', '1', 'yes', 'Yes'):
            result = SettingRepository._parse_value(val, 'bool')
            assert result is True, f'Failed for {val}'

    def test_parse_bool_false(self):
        for val in ('false', 'False', 'FALSE', '0', 'no', 'No', ''):
            result = SettingRepository._parse_value(val, 'bool')
            assert result is False, f'Failed for {val}'

    def test_parse_json(self):
        result = SettingRepository._parse_value('{"key": "value"}', 'json')
        assert result == {'key': 'value'}

    def test_parse_json_invalid(self):
        result = SettingRepository._parse_value('not_json', 'json')
        assert result is None

    def test_parse_default_string(self):
        result = SettingRepository._parse_value('hello', 'unknown_type')
        assert result == 'hello'


class TestRoundTrip:

    def test_string_round_trip(self):
        original = 'hello world'
        value_str, value_type = SettingRepository._serialize_value(original)
        parsed = SettingRepository._parse_value(value_str, value_type)
        assert parsed == original

    def test_int_round_trip(self):
        original = 42
        value_str, value_type = SettingRepository._serialize_value(original)
        parsed = SettingRepository._parse_value(value_str, value_type)
        assert parsed == original

    def test_float_round_trip(self):
        original = 3.14
        value_str, value_type = SettingRepository._serialize_value(original)
        parsed = SettingRepository._parse_value(value_str, value_type)
        assert parsed == original

    def test_bool_round_trip(self):
        for original in (True, False):
            value_str, value_type = SettingRepository._serialize_value(original)
            parsed = SettingRepository._parse_value(value_str, value_type)
            assert parsed == original

    def test_dict_round_trip(self):
        original = {'key': 'value', 'number': 42, 'list': [1, 2, 3]}
        value_str, value_type = SettingRepository._serialize_value(original)
        parsed = SettingRepository._parse_value(value_str, value_type)
        assert parsed == original

    def test_list_round_trip(self):
        original = [1, 'two', {'three': 3}]
        value_str, value_type = SettingRepository._serialize_value(original)
        parsed = SettingRepository._parse_value(value_str, value_type)
        assert parsed == original
