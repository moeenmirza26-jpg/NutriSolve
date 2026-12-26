import {reactive} from 'vue'
// Ingredients per serving. Amounts and prices are sample values, not reference data.
export const ING=reactive({ // category, PKR per unit, unit
'Eggs':['Protein',30,''],'Chicken':['Protein',.75,'g'],'Beef':['Protein',1.1,'g'],'Rohu fish':['Protein',.7,'g'],
'Plain yogurt':['Dairy',.25,'g'],'Milk':['Dairy',.22,'ml'],'Cheese':['Dairy',2.2,'g'],
'Whole wheat flour':['Grains',.15,'g'],'Rice':['Grains',.35,'g'],'Brown rice':['Grains',.45,'g'],'Oats':['Grains',1.2,'g'],'Cracked wheat (dalia)':['Grains',.3,'g'],'Flattened rice (poha)':['Grains',.5,'g'],
'Masoor daal':['Pulses and nuts',.32,'g'],'Moong daal':['Pulses and nuts',.4,'g'],'Chickpeas':['Pulses and nuts',.38,'g'],'Roasted chana':['Pulses and nuts',.6,'g'],'Black-eyed beans':['Pulses and nuts',.4,'g'],'Gram flour (besan)':['Pulses and nuts',.35,'g'],'Peanuts':['Pulses and nuts',.7,'g'],'Almonds':['Pulses and nuts',3,'g'],'Hummus (sesame)':['Pulses and nuts',1.4,'g'],
'Potatoes':['Vegetables',.1,'g'],'Onions':['Vegetables',.15,'g'],'Tomatoes':['Vegetables',.15,'g'],'Spinach':['Vegetables',.1,'g'],'Carrots':['Vegetables',.12,'g'],'Cucumber':['Vegetables',.12,'g'],'Lettuce':['Vegetables',.3,'g'],'Peas':['Vegetables',.3,'g'],'Mint':['Vegetables',.4,'g'],
'Guava':['Fruit',.2,'g'],'Oranges':['Fruit',25,''],'Pears':['Fruit',45,''],'Apples':['Fruit',45,''],'Bananas':['Fruit',15,''],'Dates':['Fruit',12,''],'Mixed fruit':['Fruit',.3,'g'],
'Cooking oil':['Cupboard',.55,'ml']})
const R=s=>s.split(';').map(x=>{const i=x.lastIndexOf(' ');return[x.slice(0,i).trim(),+x.slice(i+1)]})
const roti='Whole wheat flour 45'
export const INGS=[
[`Eggs 2;Onions 30;Tomatoes 30;Cooking oil 5;${roti}`,'Oats 50;Milk 240;Bananas 1','Gram flour (besan) 60;Onions 30;Plain yogurt 60;Mint 5;Cooking oil 8',`Eggs 2;Onions 40;Tomatoes 40;Cooking oil 6;${roti}`,'Cracked wheat (dalia) 45;Milk 200;Dates 2','Flattened rice (poha) 60;Peas 30;Potatoes 60;Cooking oil 8','Whole wheat flour 60;Potatoes 90;Plain yogurt 120;Cooking oil 8','Gram flour (besan) 60;Onions 30;Tomatoes 50;Cooking oil 8','Mixed fruit 230;Almonds 20'],
['Masoor daal 60;Rice 50;Tomatoes 40;Cucumber 50;Cooking oil 8','Chicken 110;Whole wheat flour 55;Lettuce 30;Cucumber 80;Cooking oil 6',`Chicken 140;Spinach 150;Onions 40;Cooking oil 10;${roti}`,'Chickpeas 80;Onions 40;Tomatoes 50;Plain yogurt 80;Cooking oil 8','Rohu fish 120;Tomatoes 60;Onions 40;Rice 50;Cooking oil 10','Chicken 100;Rice 70;Onions 30;Plain yogurt 60;Cooking oil 10','Chicken 150;Lettuce 60;Cucumber 60;Tomatoes 60;Cooking oil 10','Chicken 110;Rice 65;Plain yogurt 30;Onions 40;Tomatoes 40;Cooking oil 9','Beef 110;Potatoes 100;Onions 40;Rice 45;Cooking oil 10'],
['Guava 150;Plain yogurt 120','Eggs 1;Oranges 1','Roasted chana 18;Peanuts 12','Pears 1;Cheese 25','Carrots 120;Hummus (sesame) 45','Mixed fruit 200','Apples 1;Milk 120','Roasted chana 35','Bananas 1;Dates 2'],
[`Chicken 150;Plain yogurt 80;Cucumber 40;Cooking oil 8;${roti}`,'Black-eyed beans 75;Brown rice 45;Onions 40;Tomatoes 50;Cooking oil 8','Rohu fish 150;Carrots 80;Spinach 80;Potatoes 80;Cooking oil 12',`Beef 140;Carrots 60;Potatoes 80;Peas 40;Cooking oil 9;${roti}`,`Moong daal 75;Tomatoes 40;Cucumber 50;Cooking oil 9;${roti}`,`Potatoes 160;Spinach 150;Plain yogurt 80;Cooking oil 10;${roti}`,'Masoor daal 70;Rice 60;Cucumber 40;Tomatoes 40;Onions 20;Cooking oil 8','Chicken 150;Rice 55;Carrots 50;Peas 40;Cooking oil 9','Beef 130;Rice 55;Carrots 50;Potatoes 60;Cooking oil 9']].map(a=>a.map(R))
export const price=ing=>ing.reduce((a,[n,q])=>a+(ING[n]?.[1]||0)*q,0)
export const amount=(n,q)=>{const u=ING[n]?.[2]??'g';if(!u){const v=Math.ceil(q*2)/2;return String(v)}return q>=1000?`${(q/1000).toFixed(1)} ${u==='ml'?'litres':'kg'}`:`${Math.round(q/5)*5||Math.round(q)} ${u}`}
