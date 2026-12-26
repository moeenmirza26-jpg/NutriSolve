export const lowercaseMessage = 'Use lowercase letters in your email address.'
export const passwordHint = 'Use at least 8 characters, one uppercase letter and one special character (such as !, @ or #).'
export function validateAuth(email, password, registering) {
  if (email !== email.toLowerCase()) return lowercaseMessage
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return 'Enter a valid email address.'
  if (!password) return 'Enter your password.'
  if (registering && (password.length < 8 || password.length > 128 || !/[A-Z]/.test(password) || !/[\p{P}\p{S}]/u.test(password))) return passwordHint
  return ''
}
export function authError(status, detail, registering) {
  if (status === 401) return 'Invalid email or password.'
  if (status === 409) return 'This email is already registered.'
  if (status === 422) {
    if (Array.isArray(detail)) {
      const field = detail.find(item => item.loc?.at(-1) === 'email')
      if (field) return field.msg?.includes(lowercaseMessage) ? lowercaseMessage : 'Enter a valid email address.'
      if (detail.some(item => item.loc?.at(-1) === 'password')) return registering ? passwordHint : 'Enter your password.'
      if (registering && detail.some(item => item.loc?.at(-1) === 'full_name')) return 'Enter a valid full name.'
    }
    return registering && typeof detail === 'string' ? detail : 'Check your sign-in details and try again.'
  }
  return typeof detail === 'string' ? detail : 'Request failed. Please try again.'
}
export function newPasswordError(password, confirm) {
  if (password.length < 8 || password.length > 128 || !/[A-Z]/.test(password) || !/[\p{P}\p{S}]/u.test(password)) return passwordHint
  if (password !== confirm) return 'The new passwords do not match.'
  return ''
}
