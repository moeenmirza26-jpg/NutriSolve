// First letters of the first two words of a name, for avatars. "Hina Saleem" becomes "HS".
export function initialsOf(name) {
  return (name || '')
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('')
}
