import test from 'node:test'
import assert from 'node:assert/strict'
import {
  readInviteToken, inviteFailureState, inviteStatusLabel, resendErrorMessage,
  INVITE_EXPIRED_MESSAGE, INVITE_USED_MESSAGE, EMAIL_TAKEN_MESSAGE,
} from '../src/invite.js'

test('token is read from the hash part of the address', () => {
  assert.equal(readInviteToken('#token=abc123'), 'abc123')
  assert.equal(readInviteToken('token=abc123'), 'abc123')
})

test('missing or empty token gives an empty string', () => {
  assert.equal(readInviteToken(''), '')
  assert.equal(readInviteToken('#other=1'), '')
  assert.equal(readInviteToken(undefined), '')
})

test('unknown link is invalid', () => assert.equal(inviteFailureState(404), 'invalid'))
test('expired link is expired', () => assert.equal(inviteFailureState(410, INVITE_EXPIRED_MESSAGE), 'expired'))
test('used link is used', () => assert.equal(inviteFailureState(410, INVITE_USED_MESSAGE), 'used'))
test('server error is unreachable, not invalid', () => assert.equal(inviteFailureState(500, 'boom'), 'unreachable'))

test('pending, expired and failed get labels; accepted and none do not', () => {
  assert.equal(inviteStatusLabel('pending'), 'Invite pending')
  assert.equal(inviteStatusLabel('expired'), 'Link expired')
  assert.equal(inviteStatusLabel('failed'), 'Invite not sent')
  assert.equal(inviteStatusLabel('accepted'), '')
  assert.equal(inviteStatusLabel(null), '')
})

test('taken email on resend gives the email message', () => {
  assert.equal(resendErrorMessage(409, 'An account with that email already exists'), EMAIL_TAKEN_MESSAGE)
})

test('already-accepted resend gives the server message, not the email one', () => {
  assert.equal(resendErrorMessage(409, 'This patient has already set a password'), 'This patient has already set a password')
})

test('bad email on resend asks for lowercase', () => {
  assert.equal(resendErrorMessage(422, []), 'Enter a valid email address in lowercase letters.')
})
