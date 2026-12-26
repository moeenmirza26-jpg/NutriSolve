-- KAN-96: recipes and their ingredients.
-- Additive only: creates new tables and indexes, drops and rewrites nothing.
-- Safe to run repeatedly.
--
-- Numbers: PostgreSQL NUMERIC accepts 'NaN' and 'Infinity', and sorts NaN above every number.
-- Every numeric check below has both a lower and an upper bound, so NaN and Infinity fail the upper bound.
-- NULL means unknown for nutrients and for allergens (never 0 or an empty list).

CREATE TABLE IF NOT EXISTS recipes (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    servings INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    calories_kcal NUMERIC(10,2),
    protein_g NUMERIC(10,2),
    carbs_g NUMERIC(10,2),
    fat_g NUMERIC(10,2),
    salt_g NUMERIC(10,2),
    free_sugars_g NUMERIC(10,2),
    saturated_fat_g NUMERIC(10,2),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS recipe_ingredients (
    id UUID PRIMARY KEY,
    recipe_id UUID NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
    position INTEGER NOT NULL,
    name TEXT NOT NULL,
    amount NUMERIC(10,2) NOT NULL,
    unit TEXT NOT NULL,
    allergens TEXT[]
);

CREATE UNIQUE INDEX IF NOT EXISTS recipes_name_lower_key ON recipes (lower(name));
CREATE UNIQUE INDEX IF NOT EXISTS recipe_ingredients_position_key ON recipe_ingredients (recipe_id, position);

DO $$
BEGIN
    -- Names: trimmed, no double spaces, 1 to 120 characters.
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_name_format') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_name_format
            CHECK (name = btrim(name) AND name !~ '\s\s' AND char_length(name) BETWEEN 1 AND 120);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_servings_range') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_servings_range CHECK (servings BETWEEN 1 AND 50);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_status_values') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_status_values CHECK (status IN ('draft', 'approved'));
    END IF;
    -- Per serving upper limits: energy 5000 kcal, salt 50 g, grams of macronutrients 500.
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_calories_range') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_calories_range
            CHECK (calories_kcal IS NULL OR (calories_kcal >= 0 AND calories_kcal <= 5000));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_protein_range') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_protein_range
            CHECK (protein_g IS NULL OR (protein_g >= 0 AND protein_g <= 500));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_carbs_range') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_carbs_range
            CHECK (carbs_g IS NULL OR (carbs_g >= 0 AND carbs_g <= 500));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_fat_range') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_fat_range
            CHECK (fat_g IS NULL OR (fat_g >= 0 AND fat_g <= 500));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_salt_range') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_salt_range
            CHECK (salt_g IS NULL OR (salt_g >= 0 AND salt_g <= 50));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_free_sugars_range') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_free_sugars_range
            CHECK (free_sugars_g IS NULL OR (free_sugars_g >= 0 AND free_sugars_g <= 500));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_saturated_fat_range') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_saturated_fat_range
            CHECK (saturated_fat_g IS NULL OR (saturated_fat_g >= 0 AND saturated_fat_g <= 500));
    END IF;

    -- Ingredients: position from 0, name trimmed and 1 to 80 characters, amount above 0 and up to 10000.
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipe_ingredients_position_range') THEN
        ALTER TABLE recipe_ingredients ADD CONSTRAINT recipe_ingredients_position_range CHECK (position >= 0);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipe_ingredients_name_format') THEN
        ALTER TABLE recipe_ingredients ADD CONSTRAINT recipe_ingredients_name_format
            CHECK (name = btrim(name) AND name !~ '\s\s' AND char_length(name) BETWEEN 1 AND 80);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipe_ingredients_amount_range') THEN
        ALTER TABLE recipe_ingredients ADD CONSTRAINT recipe_ingredients_amount_range
            CHECK (amount > 0 AND amount <= 10000);
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipe_ingredients_unit_values') THEN
        ALTER TABLE recipe_ingredients ADD CONSTRAINT recipe_ingredients_unit_values
            CHECK (unit IN ('g', 'ml', 'piece'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipe_ingredients_allergen_codes') THEN
        ALTER TABLE recipe_ingredients ADD CONSTRAINT recipe_ingredients_allergen_codes
            CHECK (allergens IS NULL OR allergens <@ ARRAY['peanuts', 'tree_nuts', 'milk', 'eggs', 'wheat', 'fish', 'shellfish', 'sesame']::TEXT[]);
    END IF;
END $$;
