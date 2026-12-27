// KAN-106: small pure helpers for the sign-in invite screens. They hold the rules, so they can be tested without a browser.

// Messages the server sends for invite links. They must match backend/auth.py.
export const INVITE_EXPIRED_MESSAGE = 'This link has expired.'
export const INVITE_USED_MESSAGE = 'This link was already used.'
export const INVITE_UNREACHABLE_MESSAGE = 'We could not check this link. Check your connection and try again.'
export const EMAIL_TAKEN_MESSAGE = 'An account with that email already exists.'

// The token is in the # part of the address. Reading it there keeps it out of the server's logs.
export function readInviteToken(hash) {
  return new URLSearchParams(String(hash ?? '').replace(/^#/, '')).get('token') ?? ''
}

// Which invite screen to show when the check or accept call fails.
export function inviteFailureState(status, detail) {
  if (status === 404) return 'invalid'
  if (status === 410) return detail === INVITE_EXPIRED_MESSAGE ? 'expired' : 'used'
  return 'unreachable'
}

// The short label on patient lists. Accepted and missing invites have no label.
export function inviteStatusLabel(status) {
  return { pending: 'Invite pending', expired: 'Link expired', failed: 'Invite not sent' }[status] ?? ''
}

// The message for a failed resend or email change, from the status code and the server's detail.
export function resendErrorMessage(status, detail) {
  if (status === 401) return 'Session expired. Please sign in again.'
  if (status === 403) return 'This account does not have dietitian access.'
  if (status === 404) return 'This patient is not assigned to you.'
  if (status === 409 && typeof detail === 'string' && detail.includes('email')) return EMAIL_TAKEN_MESSAGE
  if (status === 422) return 'Enter a valid email address in lowercase letters.'
  return typeof detail === 'string' ? detail : 'Could not send the invite. Try again.'
}
