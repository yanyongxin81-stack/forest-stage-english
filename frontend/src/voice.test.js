import {describe,it,expect} from 'vitest'
import {WebSpeechVoiceProvider} from './voice'
describe('voice provider',()=>{it('reports unsupported without browser speech API',()=>{expect(new WebSpeechVoiceProvider().supported()).toBe(false)})})
