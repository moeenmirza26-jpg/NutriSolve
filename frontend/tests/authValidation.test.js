import test from 'node:test'
import assert from 'node:assert/strict'
import { validateAuth, authError, lowercaseMessage } from '../src/authValidation.js'
const email = 'patient@example.com'
for (const [password, valid] of [['Abcdefg!',true],['LongerPassword!',true],['Abcdef!',false],['abcdefg!',false],['Abcdefgh',false],['Abcdefg ',false]]) {
  test(`registration ${JSON.stringify(password)}`, () => assert.equal(validateAuth(email,password,true)==='',valid))
}
for (const registering of [true,false]) test(`uppercase email registration=${registering}`,()=>assert.equal(validateAuth('patient@Example.com','Abcdefg!',registering),lowercaseMessage))
test('legacy password at sign-in',()=>assert.equal(validateAuth(email,'oldpassword',false),''))
test('invalid sign-in email',()=>assert.equal(validateAuth('invalid','oldpassword',false),'Enter a valid email address.'))
test('sign-in 422 regression',()=>assert.equal(authError(422,[{loc:['body','email'],msg:'invalid'}],false),'Enter a valid email address.'))
test('sign-in 401',()=>assert.equal(authError(401,{},false),'Invalid email or password.'))
test('sign-in uppercase API response',()=>assert.equal(authError(422,[{loc:['body','email'],msg:lowercaseMessage}],false),lowercaseMessage))
import { newPasswordError } from '../src/authValidation.js'
test('new password accepted when it meets the rules and matches', () => assert.equal(newPasswordError('Abcdefg!', 'Abcdefg!'), ''))
test('new password confirmation mismatch', () => assert.equal(newPasswordError('Abcdefg!', 'Abcdefg?'), 'The new passwords do not match.'))
test('new password rejected when weak', () => assert.notEqual(newPasswordError('weakpass', 'weakpass'), ''))
