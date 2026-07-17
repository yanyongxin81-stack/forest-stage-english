import {describe,it,expect} from 'vitest'
import {WebSpeechVoiceProvider} from './voice'
describe('voice provider',()=>{
  it('reports unsupported without browser speech API',()=>{expect(new WebSpeechVoiceProvider().supported()).toBe(false)})
  it('safely ignores controls when speech is unavailable',()=>{const p=new WebSpeechVoiceProvider();expect(()=>{p.stop();p.pause();p.resume()}).not.toThrow();expect(p.speak('hello')).toBe(false)})
})
