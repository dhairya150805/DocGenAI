"""
Entity Analyzer — Extracts entities, attributes, and relationships from repository code
for ER diagram generation.

Scans for: ORM models (SQLAlchemy, Django, Mongoose, Prisma), Pydantic/dataclass models,
SQL DDL, migration files, schema definitions, and entity-like class structures.
"""

import re
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

# ── Patterns for entity/model detection ──────────────────────────────────────

# SQLAlchemy model: class User(Base): or class User(db.Model):
_SQLA_CLASS = re.compile(
    r'class\s+(\w+)\s*\(.*(?:Base|Model|db\.Model|DeclarativeBase).*\)\s*:',
    re.IGNORECASE,
)

# Django model: class User(models.Model):
_DJANGO_CLASS = re.compile(
    r'class\s+(\w+)\s*\(.*models\.Model.*\)\s*:',
)

# Pydantic model: class User(BaseModel): or class User(BaseModel, table=True):
_PYDANTIC_CLASS = re.compile(
    r'class\s+(\w+)\s*\(.*BaseModel.*\)\s*:',
)

# Generic dataclass: @dataclass class User:
_DATACLASS = re.compile(
    r'@dataclass.*\nclass\s+(\w+)',
    re.MULTILINE,
)

# Mongoose schema: new Schema({ or mongoose.Schema({
_MONGOOSE = re.compile(
    r'(?:new\s+(?:mongoose\.)?Schema|mongoose\.model)\s*\(\s*[\'"]?(\w+)[\'"]?',
    re.IGNORECASE,
)

# Prisma model: model User {
_PRISMA_MODEL = re.compile(
    r'^model\s+(\w+)\s*\{',
    re.MULTILINE,
)

# SQL CREATE TABLE
_SQL_CREATE = re.compile(
    r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`"\']?(\w+)[`"\']?',
    re.IGNORECASE,
)

# TypeORM @Entity() class
_TYPEORM = re.compile(
    r'@Entity\s*\(.*\)\s*\n\s*(?:export\s+)?class\s+(\w+)',
    re.MULTILINE,
)

# SQLAlchemy Column patterns
_SQLA_COLUMN = re.compile(
    r'(\w+)\s*=\s*(?:db\.)?Column\s*\(\s*(?:db\.)?(\w+)',
)

# SQLAlchemy mapped_column patterns
_SQLA_MAPPED = re.compile(
    r'(\w+)\s*:\s*Mapped\[([^\]]+)\]',
)

# Django field patterns
_DJANGO_FIELD = re.compile(
    r'(\w+)\s*=\s*models\.(\w+Field)\s*\(',
)

# Pydantic / dataclass field: name: str or name: Optional[int]
_TYPED_FIELD = re.compile(
    r'^\s+(\w+)\s*:\s*(?:Optional\[)?(\w+)',
    re.MULTILINE,
)

# Foreign key patterns
_FK_SQLA = re.compile(
    r'(\w+)\s*=\s*(?:db\.)?Column\s*\(.*ForeignKey\s*\([\'"](\w+)\.(\w+)',
)

_FK_DJANGO = re.compile(
    r'(\w+)\s*=\s*models\.ForeignKey\s*\(\s*[\'"]?(\w+)',
)

# Relationship patterns
_REL_SQLA = re.compile(
    r'(\w+)\s*=\s*(?:db\.)?relationship\s*\(\s*[\'"](\w+)',
)

_REL_DJANGO_M2M = re.compile(
    r'(\w+)\s*=\s*models\.ManyToManyField\s*\(\s*[\'"]?(\w+)',
)

_REL_DJANGO_O2O = re.compile(
    r'(\w+)\s*=\s*models\.OneToOneField\s*\(\s*[\'"]?(\w+)',
)

# Prisma field with relation: userId Int @relation(...)  or  posts Post[]
_PRISMA_FIELD = re.compile(
    r'^\s+(\w+)\s+(\w+)(\[\])?\s*(?:@.*)?$',
    re.MULTILINE,
)

_PRISMA_RELATION = re.compile(
    r'@relation\s*\(\s*fields:\s*\[(\w+)\].*references:\s*\[(\w+)\]',
)

# SQL column in CREATE TABLE
_SQL_COLUMN = re.compile(
    r'^\s+[`"\']?(\w+)[`"\']?\s+(INTEGER|INT|BIGINT|SMALLINT|VARCHAR|TEXT|CHAR|BOOLEAN|BOOL|FLOAT|DOUBLE|DECIMAL|NUMERIC|DATE|DATETIME|TIMESTAMP|BLOB|JSON|UUID|SERIAL)',
    re.IGNORECASE | re.MULTILINE,
)

_SQL_FK = re.compile(
    r'FOREIGN\s+KEY\s*\(\s*[`"\']?(\w+)[`"\']?\s*\)\s*REFERENCES\s+[`"\']?(\w+)[`"\']?\s*\(\s*[`"\']?(\w+)',
    re.IGNORECASE,
)

_SQL_PK = re.compile(
    r'PRIMARY\s+KEY\s*\(\s*[`"\']?(\w+)',
    re.IGNORECASE,
)

# Type mapping for cleaner output
_TYPE_MAP = {
    "integer": "int", "int": "int", "biginteger": "bigint", "bigint": "bigint",
    "smallinteger": "smallint", "smallint": "smallint", "serial": "serial",
    "string": "string", "str": "string", "varchar": "string", "text": "text",
    "char": "string", "boolean": "bool", "bool": "bool",
    "float": "float", "double": "double", "decimal": "decimal", "numeric": "decimal",
    "date": "date", "datetime": "datetime", "timestamp": "datetime",
    "list": "list", "dict": "dict", "json": "json", "uuid": "uuid",
    "charfield": "string", "textfield": "text", "integerfield": "int",
    "floatfield": "float", "booleanfield": "bool", "datetimefield": "datetime",
    "datefield": "date", "uuidfield": "uuid", "foreignkey": "fk",
    "autofield": "int", "bigautofield": "bigint", "slugfield": "string",
    "emailfield": "string", "urlfield": "string", "filefield": "string",
    "imagefield": "string", "jsonfield": "json", "binaryfield": "blob",
    "decimalfield": "decimal", "positivebigintegerfield": "bigint",
    "positiveintegerfield": "int", "positivesmallintegerfield": "smallint",
}


def _normalize_type(raw_type: str) -> str:
    """Normalize a type string to a clean short form."""
    clean = raw_type.strip().split("[")[0].split("(")[0].lower()
    return _TYPE_MAP.get(clean, clean)


# ── File relevance detection ─────────────────────────────────────────────────

_ENTITY_FILE_KEYWORDS = (
    "model", "schema", "entity", "table", "migration", "orm",
    "database", "db", "prisma", "mongoose", "sequelize",
)

_ENTITY_FILE_EXTENSIONS = {".py", ".js", ".ts", ".jsx", ".tsx", ".prisma", ".sql", ".graphql"}


def _is_entity_relevant_file(file_info) -> bool:
    """Check if a file is likely to contain entity/model definitions."""
    path_lower = file_info.path.lower()
    ext = Path(file_info.path).suffix.lower()

    if ext not in _ENTITY_FILE_EXTENSIONS:
        return False

    # Check filename/path for entity-related keywords
    if any(kw in path_lower for kw in _ENTITY_FILE_KEYWORDS):
        return True

    # Check imports for ORM/schema libraries
    imports_lower = " ".join(file_info.imports).lower()
    orm_hints = ("sqlalchemy", "django", "models", "mongoose", "prisma",
                 "typeorm", "sequelize", "peewee", "tortoise", "pydantic",
                 "basemodel", "dataclass", "schema")
    if any(hint in imports_lower for hint in orm_hints):
        return True

    # Check if file has classes that might be entities
    if file_info.classes:
        return True

    return False


# ── Main analysis function ───────────────────────────────────────────────────

def analyze_entities(metadata, chunks: list) -> Dict[str, Any]:
    """
    Analyze the repository for entities, attributes, and relationships.

    Returns a structured dict:
    {
        "entities": [
            {"name": "User", "attributes": [{"name": "id", "type": "int", "is_primary": True}, ...], "source": "models.py"},
            ...
        ],
        "relationships": [
            {"from": "User", "to": "Project", "type": "one-to-many", "label": "owns"},
            ...
        ],
        "schema_sources": ["backend/models.py", "prisma/schema.prisma", ...],
        "summary": "Found 5 entities with 12 relationships from SQLAlchemy models."
    }
    """
    entities: Dict[str, Dict] = {}  # name -> {attributes, source, kind}
    relationships: List[Dict] = []
    schema_sources: List[str] = []

    # Collect relevant file contents from chunks
    relevant_files = set()
    for f in metadata.files:
        if _is_entity_relevant_file(f):
            relevant_files.add(f.path)
            schema_sources.append(f.path)

    # Group chunk contents by file
    file_contents: Dict[str, str] = {}
    for chunk in chunks:
        fp = chunk.file_path if hasattr(chunk, "file_path") else chunk.get("file_path", "")
        if fp in relevant_files:
            content = chunk.content if hasattr(chunk, "content") else chunk.get("content", "")
            file_contents.setdefault(fp, "")
            file_contents[fp] += "\n" + content

    # Also scan files from metadata for class/function info
    for f in metadata.files:
        if f.path not in relevant_files:
            continue

        # Try to read file content if not in chunks
        if f.path not in file_contents:
            try:
                content = Path(f.absolute_path).read_text(errors="ignore")[:20000]
                file_contents[f.path] = content
            except Exception:
                pass

    # ── Extract entities from each relevant file ─────────────────────────
    for fpath, content in file_contents.items():
        _extract_from_file(fpath, content, entities, relationships)

    # ── Also infer entities from metadata class info ─────────────────────
    for f in metadata.files:
        for cls_name in f.classes:
            if cls_name not in entities and _looks_like_entity_name(cls_name):
                # Only infer if file has ORM-related imports
                imports_str = " ".join(f.imports).lower()
                if any(kw in imports_str for kw in ("model", "schema", "entity", "table", "basemodel", "dataclass")):
                    entities[cls_name] = {
                        "name": cls_name,
                        "attributes": [],
                        "source": f.path,
                        "kind": "inferred",
                    }

    # ── Deduplicate relationships ────────────────────────────────────────
    seen_rels = set()
    deduped_rels = []
    for rel in relationships:
        key = (rel["from"], rel["to"], rel["type"])
        if key not in seen_rels:
            seen_rels.add(key)
            deduped_rels.append(rel)

    # ── Build summary ────────────────────────────────────────────────────
    entity_list = list(entities.values())
    kinds = set(e.get("kind", "unknown") for e in entity_list)
    kind_str = ", ".join(sorted(kinds)) if kinds else "code analysis"

    summary = f"Found {len(entity_list)} entities with {len(deduped_rels)} relationships from {kind_str}."

    return {
        "entities": entity_list,
        "relationships": deduped_rels,
        "schema_sources": sorted(set(schema_sources)),
        "summary": summary,
    }


def _extract_from_file(fpath: str, content: str, entities: Dict, relationships: List):
    """Extract entities and relationships from a single file."""

    # ── SQLAlchemy models ────────────────────────────────────────────────
    for m in _SQLA_CLASS.finditer(content):
        name = m.group(1)
        attrs = _extract_sqla_attributes(content, name)
        entities[name] = {"name": name, "attributes": attrs, "source": fpath, "kind": "sqlalchemy"}

    # ── Django models ────────────────────────────────────────────────────
    for m in _DJANGO_CLASS.finditer(content):
        name = m.group(1)
        attrs = _extract_django_attributes(content, name)
        entities[name] = {"name": name, "attributes": attrs, "source": fpath, "kind": "django"}

    # ── Pydantic models ──────────────────────────────────────────────────
    for m in _PYDANTIC_CLASS.finditer(content):
        name = m.group(1)
        # Skip if already detected as ORM
        if name not in entities:
            attrs = _extract_typed_attributes(content, name)
            entities[name] = {"name": name, "attributes": attrs, "source": fpath, "kind": "pydantic"}

    # ── Dataclasses ──────────────────────────────────────────────────────
    for m in _DATACLASS.finditer(content):
        name = m.group(1)
        if name not in entities:
            attrs = _extract_typed_attributes(content, name)
            entities[name] = {"name": name, "attributes": attrs, "source": fpath, "kind": "dataclass"}

    # ── Prisma models ────────────────────────────────────────────────────
    if fpath.endswith(".prisma"):
        _extract_prisma_models(content, entities, relationships, fpath)

    # ── SQL CREATE TABLE ─────────────────────────────────────────────────
    if fpath.endswith(".sql") or "migration" in fpath.lower():
        _extract_sql_tables(content, entities, relationships, fpath)

    # ── Mongoose schemas ─────────────────────────────────────────────────
    for m in _MONGOOSE.finditer(content):
        name = m.group(1)
        if name not in entities:
            entities[name] = {"name": name, "attributes": [], "source": fpath, "kind": "mongoose"}

    # ── TypeORM entities ─────────────────────────────────────────────────
    for m in _TYPEORM.finditer(content):
        name = m.group(1)
        if name not in entities:
            attrs = _extract_typed_attributes(content, name)
            entities[name] = {"name": name, "attributes": attrs, "source": fpath, "kind": "typeorm"}

    # ── SQLAlchemy FK relationships ──────────────────────────────────────
    for m in _FK_SQLA.finditer(content):
        field_name, ref_table, ref_col = m.group(1), m.group(2), m.group(3)
        # Find which entity owns this FK
        owner = _find_owner_entity(content, m.start(), entities)
        if owner and ref_table:
            # Try to find the target entity (table name -> class name)
            target = _table_to_entity(ref_table, entities)
            relationships.append({
                "from": target or ref_table.title(),
                "to": owner,
                "type": "one-to-many",
                "label": f"has {field_name}",
            })

    # ── SQLAlchemy relationship() ────────────────────────────────────────
    for m in _REL_SQLA.finditer(content):
        field_name, target = m.group(1), m.group(2)
        owner = _find_owner_entity(content, m.start(), entities)
        if owner and target:
            relationships.append({
                "from": owner,
                "to": target,
                "type": "one-to-many",
                "label": field_name,
            })

    # ── Django FK ────────────────────────────────────────────────────────
    for m in _FK_DJANGO.finditer(content):
        field_name, target = m.group(1), m.group(2)
        owner = _find_owner_entity(content, m.start(), entities)
        if owner and target:
            relationships.append({
                "from": target,
                "to": owner,
                "type": "one-to-many",
                "label": field_name,
            })

    # ── Django M2M ───────────────────────────────────────────────────────
    for m in _REL_DJANGO_M2M.finditer(content):
        field_name, target = m.group(1), m.group(2)
        owner = _find_owner_entity(content, m.start(), entities)
        if owner and target:
            relationships.append({
                "from": owner,
                "to": target,
                "type": "many-to-many",
                "label": field_name,
            })

    # ── Django O2O ───────────────────────────────────────────────────────
    for m in _REL_DJANGO_O2O.finditer(content):
        field_name, target = m.group(1), m.group(2)
        owner = _find_owner_entity(content, m.start(), entities)
        if owner and target:
            relationships.append({
                "from": owner,
                "to": target,
                "type": "one-to-one",
                "label": field_name,
            })


def _extract_sqla_attributes(content: str, class_name: str) -> List[Dict]:
    """Extract attributes from a SQLAlchemy model class."""
    attrs = []
    seen = set()
    class_block = _get_class_block(content, class_name)
    if not class_block:
        return attrs

    # Column() fields
    for m in _SQLA_COLUMN.finditer(class_block):
        name, raw_type = m.group(1), m.group(2)
        if name not in seen and not name.startswith("_"):
            is_pk = "primary_key" in class_block[m.start():m.end() + 100]
            attrs.append({"name": name, "type": _normalize_type(raw_type), "is_primary": is_pk})
            seen.add(name)

    # Mapped[] fields
    for m in _SQLA_MAPPED.finditer(class_block):
        name, raw_type = m.group(1), m.group(2)
        if name not in seen and not name.startswith("_"):
            attrs.append({"name": name, "type": _normalize_type(raw_type), "is_primary": "primary" in name.lower()})
            seen.add(name)

    return attrs


def _extract_django_attributes(content: str, class_name: str) -> List[Dict]:
    """Extract attributes from a Django model class."""
    attrs = []
    seen = set()
    class_block = _get_class_block(content, class_name)
    if not class_block:
        return attrs

    for m in _DJANGO_FIELD.finditer(class_block):
        name, field_type = m.group(1), m.group(2)
        if name not in seen and not name.startswith("_"):
            is_pk = field_type.lower() in ("autofield", "bigautofield") or "primary_key" in class_block[m.start():m.end() + 80]
            attrs.append({"name": name, "type": _normalize_type(field_type), "is_primary": is_pk})
            seen.add(name)

    return attrs


def _extract_typed_attributes(content: str, class_name: str) -> List[Dict]:
    """Extract attributes from a Pydantic model or dataclass."""
    attrs = []
    seen = set()
    class_block = _get_class_block(content, class_name)
    if not class_block:
        return attrs

    for m in _TYPED_FIELD.finditer(class_block):
        name, raw_type = m.group(1), m.group(2)
        if name not in seen and not name.startswith("_") and name != "class":
            is_pk = "primary" in name.lower() or name == "id"
            attrs.append({"name": name, "type": _normalize_type(raw_type), "is_primary": is_pk})
            seen.add(name)

    return attrs


def _extract_prisma_models(content: str, entities: Dict, relationships: List, fpath: str):
    """Extract models and relationships from Prisma schema."""
    # Split into model blocks
    blocks = re.findall(r'model\s+(\w+)\s*\{(.*?)\}', content, re.DOTALL)
    for model_name, body in blocks:
        attrs = []
        for line in body.strip().splitlines():
            line = line.strip()
            if not line or line.startswith("//") or line.startswith("@@"):
                continue
            parts = line.split()
            if len(parts) >= 2:
                fname, ftype = parts[0], parts[1]
                if fname.startswith("@"):
                    continue
                is_pk = "@id" in line
                is_array = ftype.endswith("[]")
                clean_type = ftype.rstrip("[]").rstrip("?")

                # Check if it's a relation to another model
                if clean_type[0:1].isupper() and clean_type not in ("String", "Int", "Float", "Boolean", "DateTime", "Json", "Bytes", "BigInt", "Decimal"):
                    rel_type = "many-to-many" if is_array else "one-to-many"
                    relationships.append({
                        "from": model_name,
                        "to": clean_type,
                        "type": rel_type,
                        "label": fname,
                    })
                else:
                    attrs.append({
                        "name": fname,
                        "type": _normalize_type(clean_type),
                        "is_primary": is_pk,
                    })

        entities[model_name] = {"name": model_name, "attributes": attrs, "source": fpath, "kind": "prisma"}


def _extract_sql_tables(content: str, entities: Dict, relationships: List, fpath: str):
    """Extract tables from SQL CREATE TABLE statements."""
    # Find each CREATE TABLE block
    table_blocks = re.finditer(
        r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?[`"\']?(\w+)[`"\']?\s*\((.*?)\)\s*;',
        content, re.IGNORECASE | re.DOTALL,
    )
    for m in table_blocks:
        table_name = m.group(1)
        body = m.group(2)

        attrs = []
        pk_names = set()

        # Find PRIMARY KEY constraints
        for pk in _SQL_PK.finditer(body):
            pk_names.add(pk.group(1).lower())

        # Find columns
        for col in _SQL_COLUMN.finditer(body):
            col_name, col_type = col.group(1), col.group(2)
            col_line = body[col.start():col.end() + 80]
            is_pk = col_name.lower() in pk_names or "PRIMARY KEY" in col_line.upper()
            attrs.append({
                "name": col_name,
                "type": _normalize_type(col_type),
                "is_primary": is_pk,
            })

        # Find FK constraints
        for fk in _SQL_FK.finditer(body):
            fk_col, ref_table, ref_col = fk.group(1), fk.group(2), fk.group(3)
            relationships.append({
                "from": ref_table.title(),
                "to": table_name.title(),
                "type": "one-to-many",
                "label": fk_col,
            })

        entity_name = table_name.title().replace("_", "")
        entities[entity_name] = {"name": entity_name, "attributes": attrs, "source": fpath, "kind": "sql"}


def _get_class_block(content: str, class_name: str) -> Optional[str]:
    """Extract the body of a class definition."""
    pattern = re.compile(rf'^class\s+{re.escape(class_name)}\s*[\(:].*?$', re.MULTILINE)
    m = pattern.search(content)
    if not m:
        return None

    start = m.start()
    lines = content[start:].split("\n")
    if len(lines) < 2:
        return None

    # Find the indented block
    block_lines = [lines[0]]
    base_indent = len(lines[1]) - len(lines[1].lstrip()) if len(lines) > 1 and lines[1].strip() else 4

    for line in lines[1:]:
        stripped = line.strip()
        if not stripped:
            block_lines.append(line)
            continue
        indent = len(line) - len(line.lstrip())
        if indent >= base_indent:
            block_lines.append(line)
        else:
            break

    return "\n".join(block_lines)


def _find_owner_entity(content: str, pos: int, entities: Dict) -> Optional[str]:
    """Find which class owns a field at a given position."""
    # Walk backwards from pos to find the nearest class definition
    before = content[:pos]
    class_matches = list(re.finditer(r'class\s+(\w+)\s*[\(:]', before))
    if class_matches:
        candidate = class_matches[-1].group(1)
        if candidate in entities:
            return candidate
    return None


def _table_to_entity(table_name: str, entities: Dict) -> Optional[str]:
    """Try to map a SQL table name to a known entity class name."""
    # Direct match
    if table_name in entities:
        return table_name
    # Title case
    title = table_name.title().replace("_", "")
    if title in entities:
        return title
    # Singular form (naive)
    if table_name.endswith("s") and table_name[:-1] in entities:
        return table_name[:-1]
    return None


def _looks_like_entity_name(name: str) -> bool:
    """Heuristic: does a class name look like a data entity?"""
    # Skip mixin, base, abstract, test classes
    lower = name.lower()
    skip = ("mixin", "base", "abstract", "test", "helper", "util", "config",
            "exception", "error", "middleware", "view", "serializer", "form",
            "admin", "command", "migration", "fixture", "factory", "mock")
    if any(s in lower for s in skip):
        return False
    return True


def build_er_analysis_text(analysis: Dict[str, Any]) -> str:
    """Convert structured entity analysis to text for LLM prompt enrichment."""
    lines = []
    lines.append("## Entity/Schema Analysis Results")
    lines.append(f"\n{analysis['summary']}")

    if analysis["schema_sources"]:
        lines.append(f"\nSchema sources: {', '.join(analysis['schema_sources'][:10])}")

    lines.append("\n### Detected Entities")
    for entity in analysis["entities"]:
        kind = entity.get("kind", "unknown")
        lines.append(f"\n**{entity['name']}** (from {entity.get('source', '?')}, type: {kind})")
        for attr in entity.get("attributes", []):
            pk = " [PK]" if attr.get("is_primary") else ""
            lines.append(f"  - {attr['name']}: {attr.get('type', '?')}{pk}")
        if not entity.get("attributes"):
            lines.append("  - (no attributes extracted)")

    if analysis["relationships"]:
        lines.append("\n### Detected Relationships")
        for rel in analysis["relationships"]:
            lines.append(f"  - {rel['from']} --[{rel['type']}]--> {rel['to']} ({rel.get('label', '')})")

    return "\n".join(lines)
