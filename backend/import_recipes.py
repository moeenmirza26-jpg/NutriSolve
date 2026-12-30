r"""KAN-117: add recipes from a CSV file, one row per ingredient. See README, "Importing recipes".

Run from the NutriSolve project root. Check the file first, then import it:
    .\backend\.venv\Scripts\python.exe .\backend\import_recipes.py recipes.csv --check
    .\backend\.venv\Scripts\python.exe .\backend\import_recipes.py recipes.csv

Uses the same DATABASE_URL configuration as the backend. Imported recipes are drafts.
A recipe with any mistake is left out whole, and names already in the database are skipped.
"""
import argparse
import csv
from uuid import uuid4

from pydantic import ValidationError

from database import connect
from recipes import _INSERT_RECIPE, _recipe_values, _write_ingredients, NUTRIENTS, PLANNING_FIELDS, RecipeIn

# These describe the whole recipe: fill them on its first row (repeating them on later rows is fine).
RECIPE_FIELDS = ('servings', *PLANNING_FIELDS, *NUTRIENTS)
REQUIRED_COLUMNS = ('recipe', 'servings', 'ingredient', 'amount', 'unit', 'allergens')
KNOWN_COLUMNS = ('recipe', *RECIPE_FIELDS, 'ingredient', 'amount', 'unit', 'allergens')


def read_rows(path: str) -> list[tuple[int, dict]]:
    """Returns (spreadsheet row number, {column: text}) for every row that is not empty."""
    try:
        with open(path, encoding='utf-8-sig', newline='') as file:
            table = list(csv.reader(file))
    except FileNotFoundError:
        raise ValueError(f'File not found: {path}')
    except UnicodeDecodeError:
        raise ValueError('Save the file as "CSV UTF-8" and try again')
    if not table:
        raise ValueError('The file is empty')
    header = [column.strip().lower() for column in table[0]]
    missing = [column for column in REQUIRED_COLUMNS if column not in header]
    if missing:
        raise ValueError(f'Missing columns: {", ".join(missing)}')
    # A misspelt column would be silently ignored, so it stops the import.
    unknown = [column for column in header if column and column not in KNOWN_COLUMNS]
    if unknown:
        raise ValueError(f'Unknown columns: {", ".join(unknown)}')
    if len(set(filter(None, header))) != len(list(filter(None, header))):
        raise ValueError('A column appears twice')

    rows = []
    for number, cells in enumerate(table[1:], start=2):
        cells = [cell.strip() for cell in cells]
        if not any(cells):
            continue
        if any(cells[len(header):]) or any(cell for column, cell in zip(header, cells) if not column):
            raise ValueError(f'Row {number} has a value outside the named columns (check for extra commas)')
        row = dict.fromkeys(KNOWN_COLUMNS, '')
        row.update((column, cell) for column, cell in zip(header, cells) if column)
        # Without a name we can't tell which recipe lost this ingredient (and maybe its allergen).
        if not row['recipe']:
            raise ValueError(f'Row {number} has no recipe name. Put the name on every row')
        rows.append((number, row))
    return rows


def _allergens(text: str):
    """Blank means not checked (None). 'none' means checked and nothing found ([])."""
    if not text:
        return None
    if text.lower() == 'none':
        return []
    return [code.strip().lower() for code in text.split(';') if code.strip()]


def _describe(error: dict, numbers: list[int]) -> str:
    location = error['loc']
    if location[:1] == ('ingredients',) and len(location) > 2:
        return f'row {numbers[location[1]]}, {location[2]}: {error["msg"]}'
    return f'row {numbers[0]}, {location[0] if location else "recipe"}: {error["msg"]}'


def build_recipes(rows) -> tuple[list[RecipeIn], list[str]]:
    """Groups rows by recipe name and validates each recipe with the same rules as the API."""
    groups: dict[str, list] = {}
    for number, row in rows:
        groups.setdefault(' '.join(row['recipe'].split()).lower(), []).append((number, row))

    recipes, rejected = [], []
    for group in groups.values():
        numbers = [number for number, _ in group]
        name = group[0][1]['recipe']
        data, problems = {'name': name}, []
        for field in RECIPE_FIELDS:
            values = {row[field].lower() for _, row in group if row[field]}
            if len(values) > 1:
                problems.append(f'rows {numbers[0]}-{numbers[-1]}: different values for {field}')
            elif values:
                data[field] = values.pop()
        data['ingredients'] = [{'name': row['ingredient'], 'amount': row['amount'],
                                'unit': row['unit'].lower(), 'allergens': _allergens(row['allergens'])}
                               for _, row in group]
        try:
            recipe = RecipeIn(**data)
        except ValidationError as error:
            problems += [_describe(detail, numbers) for detail in error.errors()]
        if problems:
            rejected.append(f'{name}: ' + '; '.join(problems))
        else:
            recipes.append(recipe)
    return recipes, rejected


def save(recipes: list[RecipeIn], check_only: bool) -> tuple[list[str], list[str]]:
    """Adds the new recipes in one transaction. Returns (added names, skipped names)."""
    added, skipped = [], []
    with connect() as conn:
        with conn.cursor() as cur:
            for recipe in recipes:
                cur.execute('SELECT 1 FROM recipes WHERE lower(name) = lower(%s)', (recipe.name,))
                if cur.fetchone():
                    skipped.append(recipe.name)
                    continue
                added.append(recipe.name)
                if check_only:
                    continue
                recipe_id = uuid4()
                cur.execute(_INSERT_RECIPE, (recipe_id, *_recipe_values(recipe),
                                             *(getattr(recipe, field) for field in PLANNING_FIELDS)))
                _write_ingredients(cur, recipe_id, recipe.ingredients)
    return added, skipped


def main() -> None:
    parser = argparse.ArgumentParser(description='Add recipes from a CSV file.')
    parser.add_argument('file', help='path to the CSV file')
    parser.add_argument('--check', action='store_true', help='report only, save nothing')
    args = parser.parse_args()
    try:
        recipes, rejected = build_recipes(read_rows(args.file))
    except ValueError as error:
        raise SystemExit(f'Nothing imported. {error}.')
    added, skipped = save(recipes, args.check)

    label = 'Ready to add' if args.check else 'Added'
    for title, lines in ((label, added), ('Skipped, name already in the database', skipped),
                         ('Rejected', rejected)):
        print(f'{title}: {len(lines)}')
        for line in lines:
            print(f'  {line}')
    if args.check:
        print('Check only. Nothing was saved.')


if __name__ == '__main__':
    main()
