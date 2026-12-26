// Sample meals for the landing page. Fixed example data, not a real patient's plan.
// Each slot has a few meals, and the week rotates through them, so the sample week looks varied.
import oats from '@/assets/food/oats.jpg'
import poha from '@/assets/food/poha.jpg'
import chilla from '@/assets/food/chilla.jpg'
import masoor from '@/assets/food/masoor.jpg'
import palak from '@/assets/food/palak.jpg'
import guava from '@/assets/food/guava.jpg'
import fruitbowl from '@/assets/food/fruitbowl.jpg'
import chaat from '@/assets/food/chaat.jpg'
import lobia from '@/assets/food/lobia.jpg'
import pear from '@/assets/food/pear.jpg'
import chanapeanut from '@/assets/food/chanapeanut.jpg'

export const weekDays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
export const slotNames = ['Breakfast', 'Lunch', 'Snack', 'Dinner']

// One list per slot, in the same order as slotNames.
const mealsBySlot = [
  [
    { name: 'Oats with banana and milk', kcal: 320, img: oats },
    { name: 'Poha with peas and potato', kcal: 300, img: poha },
    { name: 'Besan chilla, tomato chutney', kcal: 385, img: chilla },
    { name: 'Fruit bowl with almonds', kcal: 300, img: fruitbowl },
  ],
  [
    { name: 'Daal masoor, rice, salad', kcal: 480, img: masoor },
    { name: 'Chana masala, yogurt', kcal: 420, img: chaat },
    { name: 'Palak chicken, 1 roti', kcal: 490, img: palak },
    { name: 'Lobia salan, brown rice', kcal: 470, img: lobia },
  ],
  [
    { name: 'Guava and plain yogurt', kcal: 160, img: guava },
    { name: 'Pear and cheese', kcal: 320, img: pear },
  ],
  [
    { name: 'Palak chicken, 1 roti', kcal: 490, img: palak },
    { name: 'Lobia salan, brown rice', kcal: 470, img: lobia },
    { name: 'Daal masoor, rice, salad', kcal: 480, img: masoor },
    { name: 'Chana masala, yogurt', kcal: 420, img: chaat },
  ],
]

// The meal for a day (0 = Monday) and a slot (0 = breakfast).
function mealFor(day, slot) {
  const meals = mealsBySlot[slot]
  return meals[day % meals.length]
}

// The landing page's hero shows one meal with peanuts. It is flagged, then swapped for a safe one.
export const SWAP_CELL = { day: 2, slot: 2 } // Wednesday, snack
const peanutMeal = { name: 'Roasted chana and peanut mix', kcal: 325, img: chanapeanut, contains: 'peanuts' }
const safeMeal = { name: 'Pear and cheese', kcal: 320, img: pear }

const isSwapCell = (day, slot) => day === SWAP_CELL.day && slot === SWAP_CELL.slot
const base = weekDays.map((_, day) => slotNames.map((_, slot) => mealFor(day, slot)))

// The week before and after the swap. Both are 7 days, each with 4 meals in slot order.
export const sampleWeekBefore = base.map((row, day) => row.map((meal, slot) => (isSwapCell(day, slot) ? peanutMeal : meal)))
export const sampleWeek = base.map((row, day) => row.map((meal, slot) => (isSwapCell(day, slot) ? safeMeal : meal)))

// The sample day shown on phones: Thursday.
export const sampleDayName = 'Thursday'
export const sampleDay = sampleWeek[3]
export const sampleDayKcal = sampleDay.reduce((total, meal) => total + meal.kcal, 0)
