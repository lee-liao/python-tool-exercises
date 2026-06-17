"""
PDM to Mermaid ER Diagram Generator
Reads PowerDesigner .pdm files and generates Mermaid ER diagrams
"""
from dataclasses import dataclass
from xml.etree import ElementTree
from typing import List, Optional, Dict
import re


@dataclass
class DataType:
    name: str
    length: Optional[int] = None
    precision: Optional[int] = None
    scale: Optional[int] = None

    def __str__(self):
        if self.precision and self.scale:
            return f'{self.name}({self.precision},{self.scale})'
        elif self.precision:
            return f'{self.name}({self.precision})'
        elif self.length:
            return f'{self.name}({self.length})'
        return self.name


@dataclass
class Column:
    id: str
    name: str
    code: str
    required: bool
    comment: str
    data_type: DataType


@dataclass
class Key:
    id: str
    code: str
    name: str
    columns: List[Column]


@dataclass
class Index:
    id: str
    code: str
    name: str
    unique: bool
    columns: List[Column]


@dataclass
class Reference:
    """Foreign key reference"""
    id: str
    code: str
    name: str
    parent_table_id: str
    parent_table_code: str
    child_table_id: str
    child_table_code: str
    columns: List[tuple]  # (parent_column_code, child_column_code)


@dataclass
class Table:
    id: str
    name: str
    code: str
    comment: str
    columns: List[Column]
    primary_key: Optional[Key]
    keys: List[Key]
    indexes: List[Index]
    references_out: List[Reference] = None  # Foreign keys going out
    references_in: List[Reference] = None   # Foreign keys coming in


@dataclass
class Sequence:
    code: str


@dataclass
class Schema:
    db_type: str
    tables: List[Table]
    sequences: List[Sequence]
    references: List[Reference]


class PDMReader:
    """Reader for PowerDesigner PDM files with Mermaid diagram generation."""

    NAMESPACES = {
        'a': 'attribute',
        'c': 'collection',
        'o': 'object',
    }

    def __init__(self, pdm_file: str):
        """Initialize with path to .pdm file."""
        self.pdm_file = pdm_file
        self.tree = ElementTree.parse(pdm_file)
        self.root = self.tree.getroot()

    def read(self) -> Schema:
        """Parse the PDM file and return Schema object."""
        db_type = self._detect_database_type()
        tables = self._parse_tables()
        sequences = self._parse_sequences()
        references = self._parse_references(tables)

        # Link references to tables
        self._link_references(tables, references)

        return Schema(db_type=db_type, tables=tables, sequences=sequences, references=references)

    def _detect_database_type(self) -> str:
        """Detect database type from PDM file."""
        path = 'o:RootObject/c:Children/o:Model/c:TargetModels/o:TargetModel/a:Name'
        text = self._find_text(path, lowercase=True)
        if 'mysql' in text:
            return 'MySQL'
        elif 'oracle' in text:
            return 'Oracle'
        return 'Unknown'

    def _find_text(self, path: str, lowercase: bool = True) -> str:
        """Find text at given XML path."""
        text = self.root.findtext(path, '', self.NAMESPACES).strip()
        return text.lower() if lowercase else text

    def _find_nodes(self, path: str) -> List:
        """Find all nodes at given XML path."""
        return self.root.findall(path, self.NAMESPACES) or []

    def _parse_tables(self) -> List[Table]:
        """Parse all tables from PDM file."""
        table_nodes = self._find_nodes('o:RootObject/c:Children/o:Model/c:Tables/o:Table')
        tables = [self._parse_table(node) for node in table_nodes]
        return sorted(tables, key=lambda t: t.code)

    def _parse_table(self, table_node) -> Table:
        """Parse a single table."""
        table_id = table_node.attrib['Id']
        table_code = self._find_node_text(table_node, 'a:Code')
        table_name = self._find_node_text(table_node, 'a:Name')
        table_comment = self._find_node_text(table_node, 'a:Comment', lowercase=False)

        columns = self._parse_columns(table_node)
        keys, primary_key = self._parse_keys(table_node, columns)
        indexes = self._parse_indexes(table_node, columns)

        return Table(
            id=table_id,
            name=table_name if table_name != table_code else '',
            code=table_code,
            comment=table_comment,
            columns=columns,
            primary_key=primary_key,
            keys=keys,
            indexes=indexes,
            references_out=[],
            references_in=[]
        )

    def _find_node_text(self, node, path: str, lowercase: bool = True) -> str:
        """Find text within a specific node."""
        text = node.findtext(path, '', self.NAMESPACES).strip()
        return text.lower() if lowercase else text

    def _parse_columns(self, table_node) -> List[Column]:
        """Parse columns from a table."""
        column_nodes = table_node.findall('c:Columns/o:Column', self.NAMESPACES)
        columns = []

        for col_node in column_nodes:
            col_id = col_node.attrib['Id']
            name = self._find_node_text(col_node, 'a:Name')
            code = self._find_node_text(col_node, 'a:Code')
            comment = self._find_node_text(col_node, 'a:Comment', lowercase=False)
            data_type_str = self._find_node_text(col_node, 'a:DataType', lowercase=False)
            length = self._find_node_text(col_node, 'a:Length')
            required = self._find_node_text(col_node, 'a:Column.Mandatory') == '1'

            column = Column(
                id=col_id,
                name=name if name != code else '',
                code=code,
                required=required,
                comment=comment,
                data_type=self._parse_data_type(data_type_str, length)
            )
            columns.append(column)

        return columns

    def _parse_data_type(self, data_type: str, length: str) -> DataType:
        """Parse data type string."""
        m = re.fullmatch(r'(?P<type>[\w\d]*)(\((?P<precision>\d+)(,\s*(?P<scale>\d+))?\))?', data_type)
        if not m:
            return DataType(name=data_type)

        dtype = m.group('type')
        precision = self._to_int(m.group('precision'))
        scale = self._to_int(m.group('scale'))

        # Fix invalid data types (scale > precision is invalid)
        if precision and scale and scale > precision:
            # If scale > precision, it's likely an error - just use precision
            return DataType(name=dtype, length=precision)
        elif precision and scale:
            return DataType(name=dtype, precision=precision, scale=scale)
        elif precision:
            return DataType(name=dtype, length=precision)
        return DataType(name=data_type)

    def _to_int(self, value: Optional[str]) -> Optional[int]:
        """Convert string to int if possible."""
        return int(value) if value else None

    def _parse_keys(self, table_node, columns: List[Column]) -> tuple:
        """Parse primary and unique keys."""
        key_nodes = table_node.findall('c:Keys/o:Key', self.NAMESPACES)
        all_keys = []
        primary_key = None

        col_map = {c.id: c for c in columns}

        for key_node in key_nodes:
            key_id = key_node.attrib['Id']
            name = self._find_node_text(key_node, 'a:Name')
            code = self._find_node_text(key_node, 'a:ConstraintName')

            key_columns = []
            col_refs = key_node.findall('c:Key.Columns/o:Column', self.NAMESPACES)
            for ref_node in col_refs:
                ref = ref_node.attrib['Ref']
                if ref in col_map:
                    key_columns.append(col_map[ref])

            if not key_columns:
                continue

            if not code:
                code = 'uk_' + '_'.join(c.code for c in key_columns)

            all_keys.append(Key(id=key_id, code=code, name=name, columns=key_columns))

        pk_nodes = table_node.findall('c:PrimaryKey/o:Key', self.NAMESPACES)
        if pk_nodes:
            ref = pk_nodes[0].attrib['Ref']
            primary_key = next((k for k in all_keys if k.id == ref), None)
            if primary_key:
                all_keys.remove(primary_key)
                code_elem = table_node.find('a:Code', self.NAMESPACES)
                if code_elem is not None and code_elem.text:
                    primary_key.code = 'pk_' + code_elem.text.lower()

        return all_keys, primary_key

    def _parse_indexes(self, table_node, columns: List[Column]) -> List[Index]:
        """Parse indexes from a table."""
        index_nodes = table_node.findall('c:Indexes/o:Index', self.NAMESPACES)
        indexes = []
        col_map = {c.id: c for c in columns}

        for idx_node in index_nodes:
            if idx_node.findall('c:LinkedObject/o:Key', self.NAMESPACES):
                continue

            idx_id = idx_node.attrib['Id']
            name = self._find_node_text(idx_node, 'a:Name')
            code = self._find_node_text(idx_node, 'a:Code')
            unique = self._find_node_text(idx_node, 'a:Unique') == '1'

            idx_columns = []
            col_refs = idx_node.findall('c:IndexColumns/o:IndexColumn/c:Column/o:Column', self.NAMESPACES)
            for ref_node in col_refs:
                ref = ref_node.attrib['Ref']
                if ref in col_map:
                    idx_columns.append(col_map[ref])

            if not idx_columns:
                continue

            if not code:
                prefix = 'uk_' if unique else 'idx_'
                code = prefix + '_'.join(c.code for c in idx_columns)

            indexes.append(Index(
                id=idx_id,
                code=code,
                name=name,
                unique=unique,
                columns=idx_columns
            ))

        return indexes

    def _parse_sequences(self) -> List[Sequence]:
        """Parse sequences from PDM file."""
        seq_nodes = self._find_nodes('o:RootObject/c:Children/o:Model/c:Sequences/o:Sequence')
        sequences = []
        for seq_node in seq_nodes:
            code = self._find_node_text(seq_node, 'a:Code')
            sequences.append(Sequence(code=code))
        return sorted(sequences, key=lambda s: s.code)

    def _parse_references(self, tables: List[Table]) -> List[Reference]:
        """Parse foreign key references from PDM file."""
        references = []

        # Build table lookup
        table_map = {t.id: t for t in tables}

        # Find Reference objects
        ref_nodes = self._find_nodes('o:RootObject/c:Children/o:Model/c:References/o:Reference')

        for ref_node in ref_nodes:
            ref_id = ref_node.attrib['Id']
            code = self._find_node_text(ref_node, 'a:Code')
            name = self._find_node_text(ref_node, 'a:Name')

            # Get parent and child tables using find() and attrib
            parent_table_node = ref_node.find('c:ParentTable/o:Table', self.NAMESPACES)
            child_table_node = ref_node.find('c:ChildTable/o:Table', self.NAMESPACES)

            if parent_table_node is None or child_table_node is None:
                continue

            parent_table_ref = parent_table_node.attrib.get('Ref')
            child_table_ref = child_table_node.attrib.get('Ref')

            if not parent_table_ref or not child_table_ref:
                continue

            parent_table = table_map.get(parent_table_ref)
            child_table = table_map.get(child_table_ref)

            if not parent_table or not child_table:
                continue

            # Get column mappings
            columns = []
            col_mappings = ref_node.findall('c:ReferenceJoinList/o:ReferenceJoin', self.NAMESPACES)

            for mapping in col_mappings:
                parent_col_node = mapping.find('c:ParentColumn/o:Column', self.NAMESPACES)
                child_col_node = mapping.find('c:ChildColumn/o:Column', self.NAMESPACES)

                if parent_col_node is not None and child_col_node is not None:
                    parent_ref = parent_col_node.attrib.get('Ref')
                    child_ref = child_col_node.attrib.get('Ref')

                    # Find column codes
                    parent_col = next((c for c in parent_table.columns if c.id == parent_ref), None)
                    child_col = next((c for c in child_table.columns if c.id == child_ref), None)

                    if parent_col and child_col:
                        columns.append((parent_col.code, child_col.code))

            if columns:
                references.append(Reference(
                    id=ref_id,
                    code=code,
                    name=name,
                    parent_table_id=parent_table_ref,
                    parent_table_code=parent_table.code,
                    child_table_id=child_table_ref,
                    child_table_code=child_table.code,
                    columns=columns
                ))

        return references

    def _link_references(self, tables: List[Table], references: List[Reference]):
        """Link references to tables."""
        table_map = {t.id: t for t in tables}

        for ref in references:
            parent_table = table_map.get(ref.parent_table_id)
            child_table = table_map.get(ref.child_table_id)

            if parent_table:
                if parent_table.references_out is None:
                    parent_table.references_out = []
                parent_table.references_out.append(ref)

            if child_table:
                if child_table.references_in is None:
                    child_table.references_in = []
                child_table.references_in.append(ref)


def infer_relationships(tables: List[Table]) -> List[dict]:
    """Infer relationships from column naming conventions."""
    relationships = []
    table_map = {t.code: t for t in tables}

    # Common patterns for foreign key columns
    patterns = [
        (r'(.*)_id$', r'\1'),  # jc_id -> jc
        (r'(.*)_rid$', r'\1'), # jcstp_rid -> jcstp
        (r'(.*)_pk$', r'\1'),  # table_pk -> table
    ]

    for table in tables:
        for col in table.columns:
            if col.code == 'id':
                continue  # Skip primary key columns

            # Try each pattern
            for pattern, replacement in patterns:
                match = re.match(pattern, col.code)
                if match:
                    base_name = match.group(1)

                    # Try exact match first
                    if base_name in table_map:
                        relationships.append({
                            'child_table': table.code,
                            'parent_table': base_name,
                            'child_column': col.code,
                            'parent_column': 'id',
                            'inferred': True
                        })
                        break

                    # Try with common prefixes/suffixes
                    variations = [
                        f'{base_name}_base',
                        f'mro_jccube_{base_name}',
                        f'{base_name}_rel',
                        f'{base_name}_config',
                        f'{base_name}_template',
                        f'{base_name}_step',
                    ]

                    for var in variations:
                        if var in table_map:
                            relationships.append({
                                'child_table': table.code,
                                'parent_table': var,
                                'child_column': col.code,
                                'parent_column': 'id',
                                'inferred': True
                            })
                            break

    return relationships


def generate_mermaid_er_diagram(schema: Schema, max_tables: int = None, infer_rels: bool = True) -> str:
    """Generate Mermaid ER diagram from schema."""
    lines = [
        "erDiagram",
        "    %% PDM Database Schema",
        f"    %% Database Type: {schema.db_type}",
        f"    %% Tables: {len(schema.tables)}",
        ""
    ]

    # If too many tables, limit them
    tables_to_show = schema.tables[:max_tables] if max_tables else schema.tables

    # Build set of shown table codes
    shown_table_codes = {t.code for t in tables_to_show}

    # Infer relationships if requested
    inferred_relationships = []
    if infer_rels:
        inferred_relationships = infer_relationships(tables_to_show)

    # Create a set of FK columns for marking
    fk_columns = set()
    for ref in schema.references:
        if ref.child_table_code in shown_table_codes:
            for _, child_col in ref.columns:
                fk_columns.add((ref.child_table_code, child_col))
    for rel in inferred_relationships:
        if rel['child_table'] in shown_table_codes:
            fk_columns.add((rel['child_table'], rel['child_column']))

    # Generate table definitions
    for table in tables_to_show:
        # Shorten table name for Mermaid (remove prefix if too long)
        table_name = table.code
        if len(table_name) > 30:
            table_name = table_name[-25:]

        lines.append(f"    {table_name} {{")

        # Add columns
        for col in table.columns[:15]:  # Limit columns to avoid huge diagrams
            pk_marker = "PK" if table.primary_key and any(c.id == col.id for c in table.primary_key.columns) else ""
            fk_marker = "FK" if (table.code, col.code) in fk_columns else ""

            col_def = f"        {col.code} {col.data_type}"
            if pk_marker:
                col_def += f" {pk_marker}"
            if fk_marker:
                col_def += f" {fk_marker}"

            lines.append(col_def)

        lines.append("    }")
        lines.append("")

    # Generate explicit relationships from PDM
    for ref in schema.references:
        # Only show relationships for tables we're showing
        if ref.parent_table_code not in shown_table_codes or ref.child_table_code not in shown_table_codes:
            continue

        parent_name = ref.parent_table_code
        child_name = ref.child_table_code

        if len(parent_name) > 30:
            parent_name = parent_name[-25:]
        if len(child_name) > 30:
            child_name = child_name[-25:]

        # Generate relationship lines - use simple label
        for parent_col, child_col in ref.columns:
            label = child_col
            relation = f"    {child_name} ||--|{{ {parent_name} : {label}"
            lines.append(relation)

    # Generate inferred relationships
    if inferred_relationships:
        lines.append("    %% Inferred relationships from column naming")

        for rel in inferred_relationships:
            if rel['parent_table'] not in shown_table_codes or rel['child_table'] not in shown_table_codes:
                continue

            parent_name = rel['parent_table']
            child_name = rel['child_table']

            if len(parent_name) > 30:
                parent_name = parent_name[-25:]
            if len(child_name) > 30:
                child_name = child_name[-25:]

            label = rel['child_column']
            relation = f"    {child_name} ||--|{{ {parent_name} : {label}"
            lines.append(relation)

    return "\n".join(lines)


def save_mermaid_diagram(schema: Schema, output_file: str, max_tables: int = None, infer_rels: bool = True):
    """Save Mermaid diagram to file."""
    mermaid_code = generate_mermaid_er_diagram(schema, max_tables, infer_rels)

    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(mermaid_code)

    print(f"Mermaid diagram saved to: {output_file}")
    print(f"Explicit relationships: {len(schema.references)}")

    if infer_rels:
        inferred = infer_relationships(schema.tables[:max_tables] if max_tables else schema.tables)
        print(f"Inferred relationships: {len(inferred)}")


if __name__ == "__main__":
    import sys
    import io

    # Set UTF-8 encoding for stdout
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    else:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    if len(sys.argv) < 2:
        print("Usage: python pdm_mermaid.py <path_to_pdm_file> [output_file] [max_tables]")
        print("\nExamples:")
        print("  python pdm_mermaid.py model.pdm")
        print("  python pdm_mermaid.py model.pdm diagram.mmd")
        print("  python pdm_mermaid.py model.pdm diagram.mmd 20")
        sys.exit(1)

    pdm_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) >= 3 else "diagram.mmd"
    max_tables = int(sys.argv[3]) if len(sys.argv) >= 4 else None

    reader = PDMReader(pdm_file)
    schema = reader.read()
    save_mermaid_diagram(schema, output_file, max_tables)
