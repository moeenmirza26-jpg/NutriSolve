// Small previews for the "All screens" index
export const thumbs=Object.fromEntries(Object.entries(import.meta.glob('../thumbs/*.webp',{eager:true,import:'default',query:'?url'})).map(([p,u])=>[p.split('/').pop().replace('.webp',''),u]))
