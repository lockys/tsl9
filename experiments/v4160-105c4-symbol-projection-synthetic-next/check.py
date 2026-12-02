#!/usr/bin/env python3
"""Synthetic symbol projection only; this is not an ELF equivalence checker."""
from collections import Counter, defaultdict
import re


class Invalid(ValueError):
    pass


# Only these RISC-V mapping-symbol forms are modeled; other names are literal.
MAPPING = re.compile(r'^\$(x|d)(?:\.[0-9]+)?$')


def project(symbols, section_names):
    """Return a multiset of identities from decoder-shaped synthetic records.

    The caller must provide exactly one symbol table and unambiguous section names.
    Index zero is represented by UND; ABS and COMMON remain distinct special values.
    """
    if (not isinstance(section_names, (list, tuple)) or not section_names
            or any(not isinstance(n, str) for n in section_names)
            or len(section_names) >= 0xff00):
        raise Invalid('invalid section names')
    if len(section_names) != len(set(section_names)):
        raise Invalid('ambiguous section names')
    identities = []
    by_name = defaultdict(set)
    mapping_sites = Counter()
    for s in symbols:
        try:
            name = s['name']
            for field, maximum in [('section', 0xffff), ('type', 15), ('binding', 15),
                                   ('other', 255), ('value', 0xffffffff), ('size', 0xffffffff)]:
                if type(s[field]) is not int or not 0 <= s[field] <= maximum:
                    raise Invalid('invalid symbol field: ' + field)
            if not isinstance(name, str):
                raise Invalid('invalid symbol name')
            section = s['section']
        except (KeyError, TypeError) as exc:
            raise Invalid('invalid symbol record') from exc
        if section == 0:
            sec = ('special', 'UND')
        elif section == 0xfff1:
            sec = ('special', 'ABS')
        elif section == 0xfff2:
            sec = ('special', 'COMMON')
        elif 0 < section < 0xff00 and section < len(section_names):
            sec = ('section', section_names[section])
        else:
            raise Invalid('unsupported section index')
        match = MAPPING.fullmatch(name) if s['type'] == 0 and s['binding'] == 0 else None
        if match:
            if sec[0] != 'section':
                raise Invalid('mapping symbol without a section')
            site = (match.group(1), sec, s['value'])
            mapping_sites[site] += 1
            name_key = ('mapping', match.group(1))
        else:
            name_key = ('name', name)
        identity = (name_key, sec, s['type'], s['binding'], s['other'], s['value'], s['size'])
        identities.append(identity)
        # The null symbol and repeated identical records are not name ambiguity.
        if not match and not (name == '' and s['type'] == 3):
            by_name[name].add(identity)
    if any(len(values) > 1 for values in by_name.values()):
        raise Invalid('ambiguous symbol name')
    if any(count > 1 for count in mapping_sites.values()):
        raise Invalid('ambiguous mapping site')
    return Counter(identities)


def adapt_decoder(decoded):
    """Select the sole decoder symtab; reject missing or ambiguous table metadata."""
    try:
        sections, symbols = decoded['section_names'], decoded['symbols']
        if not isinstance(symbols, list) or not symbols:
            raise Invalid('missing symbol table')
        tables = {s['table'] for s in symbols}
        if (any(type(s['table']) is not int or not 0 < s['table'] < len(sections)
                or type(s['index']) is not int for s in symbols)
                or len(tables) != 1
                or [s['index'] for s in symbols] != list(range(len(symbols)))):
            raise Invalid('ambiguous symbol table')
        null = symbols[0]
        if any(null[k] != v or type(null[k]) is not type(v) for k, v in
               [('name', ''), ('section', 0), ('value', 0), ('size', 0),
                ('type', 0), ('binding', 0), ('other', 0)]):
            raise Invalid('invalid null symbol')
        project(symbols, sections)
        return symbols, sections
    except (KeyError, TypeError) as exc:
        raise Invalid('invalid decoder output') from exc


def compare(original, original_sections, split, split_sections, allowed_target=None, *, policy=None):
    """Compare multisets, optionally allowing one exact definition -> UND pair.

    allowed_target is (original_identity, split_identity), not a name wildcard.
    The named synthetic policy requires global/default FUNC -> UND NOTYPE;
    UND value and size must be zero. Both exact records must occur once.
    """
    left = project(original, original_sections)
    right = project(split, split_sections)
    if policy not in (None, 'synthetic-global-default-func-to-undef-notype'):
        raise Invalid('unsupported policy')
    if (allowed_target is None) != (policy is None):
        raise Invalid('explicit transition and policy required')
    if allowed_target is not None:
        before, after = allowed_target
        if (before[0][0] != 'name' or not before[0][1]
                or before[1][0] != 'section' or after[1] != ('special', 'UND')
                or before[0] != after[0] or before[2:5] != (2, 1, 0)
                or after[2:5] != (0, 1, 0)
                or after[5:] != (0, 0) or left[before] != 1 or right[after] != 1):
            raise Invalid('invalid or ambiguous target transition')
        left.subtract([before])
        right.subtract([after])
        left += Counter()
        right += Counter()
    return left == right
