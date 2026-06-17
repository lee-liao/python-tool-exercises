"""
Simple PDM file reader for PowerDesigner .pdm files.
Based on https://github.com/bianjp/pdmreader
"""
from dataclasses import dataclass
from xml.etree import ElementTree
from typing import List, Optional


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
class Table:
    id: str
    name: str
    code: str
    comment: str
    columns: List[Column]
    primary_key: Optional[Key]
    keys: List[Key]
    indexes: List[Index]


@dataclass
class Sequence:
    code: str


@dataclass
class Schema:
    db_type: str
    tables: List[Table]
    sequences: List[Sequence]


class PDMReader:
    """Simple reader for PowerDesigner PDM files."""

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
        return Schema(db_type=db_type, tables=tables, sequences=sequences)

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
            indexes=indexes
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
        import re
        m = re.fullmatch(r'(?P<type>[\w\d]*)(\((?P<precision>\d+)(,\s*(?P<scale>\d+))?\))?', data_type)
        if not m:
            return DataType(name=data_type)

        dtype = m.group('type')
        precision = self._to_int(m.group('precision'))
        scale = self._to_int(m.group('scale'))

        if precision and scale:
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

        # Build a column lookup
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

        # Find primary key
        pk_nodes = table_node.findall('c:PrimaryKey/o:Key', self.NAMESPACES)
        if pk_nodes:
            ref = pk_nodes[0].attrib['Ref']
            primary_key = next((k for k in all_keys if k.id == ref), None)
            if primary_key:
                all_keys.remove(primary_key)
                primary_key.code = 'pk_' + table_node.find('a:Code', self.NAMESPACES).text.lower()

        return all_keys, primary_key

    def _parse_indexes(self, table_node, columns: List[Column]) -> List[Index]:
        """Parse indexes from a table."""
        index_nodes = table_node.findall('c:Indexes/o:Index', self.NAMESPACES)
        indexes = []
        col_map = {c.id: c for c in columns}

        for idx_node in index_nodes:
            # Skip indexes linked to keys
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


def print_schema(schema: Schema):
    """Pretty print the schema information."""
    print(f"Database Type: {schema.db_type}")
    print(f"Tables: {len(schema.tables)}")
    print(f"Sequences: {len(schema.sequences)}")
    print()

    for table in schema.tables:
        print(f"{'='*60}")
        print(f"Table: {table.code}")
        if table.name:
            print(f"  Name: {table.name}")
        if table.comment:
            print(f"  Comment: {table.comment}")
        print()

        print("  Columns:")
        for col in table.columns:
            req = "NOT NULL" if col.required else "NULL"
            print(f"    - {col.code}: {col.data_type} [{req}]")
            if col.name:
                print(f"      Name: {col.name}")
            if col.comment:
                print(f"      Comment: {col.comment}")

        if table.primary_key:
            print(f"  Primary Key: {table.primary_key.code} ({', '.join(c.code for c in table.primary_key.columns)})")

        if table.keys:
            print("  Unique Keys:")
            for key in table.keys:
                cols = ', '.join(c.code for c in key.columns)
                print(f"    - {key.code}: ({cols})")

        if table.indexes:
            print("  Indexes:")
            for idx in table.indexes:
                cols = ', '.join(c.code for c in idx.columns)
                unique = "UNIQUE " if idx.unique else ""
                print(f"    - {idx.code}: {unique}({cols})")
        print()


def save_to_file(schema: Schema, output_file: str):
    """Save schema information to a UTF-8 encoded file."""
    import io
    buffer = io.StringIO()

    buffer.write(f"Database Type: {schema.db_type}\n")
    buffer.write(f"Tables: {len(schema.tables)}\n")
    buffer.write(f"Sequences: {len(schema.sequences)}\n")
    buffer.write("\n")

    for table in schema.tables:
        buffer.write(f"{'='*60}\n")
        buffer.write(f"Table: {table.code}\n")
        if table.name:
            buffer.write(f"  Name: {table.name}\n")
        if table.comment:
            buffer.write(f"  Comment: {table.comment}\n")
        buffer.write("\n")

        buffer.write("  Columns:\n")
        for col in table.columns:
            req = "NOT NULL" if col.required else "NULL"
            buffer.write(f"    - {col.code}: {col.data_type} [{req}]\n")
            if col.name:
                buffer.write(f"      Name: {col.name}\n")
            if col.comment:
                buffer.write(f"      Comment: {col.comment}\n")

        if table.primary_key:
            cols = ', '.join(c.code for c in table.primary_key.columns)
            buffer.write(f"  Primary Key: {table.primary_key.code} ({cols})\n")

        if table.keys:
            buffer.write("  Unique Keys:\n")
            for key in table.keys:
                cols = ', '.join(c.code for c in key.columns)
                buffer.write(f"    - {key.code}: ({cols})\n")

        if table.indexes:
            buffer.write("  Indexes:\n")
            for idx in table.indexes:
                cols = ', '.join(c.code for c in idx.columns)
                unique = "UNIQUE " if idx.unique else ""
                buffer.write(f"    - {idx.code}: {unique}({cols})\n")
        buffer.write("\n")

    # Write to file with UTF-8 encoding
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(buffer.getvalue())

    print(f"Output saved to: {output_file}")


if __name__ == "__main__":
    import sys
    import io

    # Set UTF-8 encoding for stdout
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    else:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

    if len(sys.argv) < 2:
        print("Usage: python pdm_reader.py <path_to_pdm_file> [output_file]")
        print("\nExamples:")
        print("  python pdm_reader.py model.pdm")
        print("  python pdm_reader.py model.pdm output.txt")
        sys.exit(1)

    pdm_file = sys.argv[1]
    reader = PDMReader(pdm_file)
    schema = reader.read()

    if len(sys.argv) >= 3:
        output_file = sys.argv[2]
        save_to_file(schema, output_file)
    else:
        print_schema(schema)
