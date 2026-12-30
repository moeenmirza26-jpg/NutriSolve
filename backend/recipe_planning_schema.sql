-- KAN-117: the fields the meal planner needs on a recipe.
-- Additive only: no tables, rows or existing columns are dropped or rewritten.
-- Safe to run repeatedly. NULL means unknown; it is never guessed.
--
-- diet_type says what the dish contains, so it can be matched to a patient's diet:
-- 'vegetarian', 'beef', 'fish' or 'other_meat' (chicken, mutton and so on).

ALTER TABLE recipes ADD COLUMN IF NOT EXISTS meal_type TEXT;
ALTER TABLE recipes ADD COLUMN IF NOT EXISTS diet_type TEXT;
ALTER TABLE recipes ADD COLUMN IF NOT EXISTS cost_per_serving_pkr INTEGER;

DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_meal_type_values') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_meal_type_values
            CHECK (meal_type IN ('breakfast', 'lunch', 'dinner', 'snack'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_diet_type_values') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_diet_type_values
            CHECK (diet_type IN ('vegetarian', 'beef', 'fish', 'other_meat'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'recipes_cost_range') THEN
        ALTER TABLE recipes ADD CONSTRAINT recipes_cost_range
            CHECK (cost_per_serving_pkr BETWEEN 1 AND 10000);
    END IF;
END $$;
