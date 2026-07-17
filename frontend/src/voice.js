export class WebSpeechVoiceProvider {
  constructor(onBoundary=()=>{}, onEnd=()=>{}) { this.onBoundary=onBoundary; this.onEnd=onEnd }
  supported() { return typeof window !== 'undefined' && 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window }
  speak(text, language='en-US', voiceId='', rate=1) {
    if (!this.supported()) return false
    this.stop(); const u=new SpeechSynthesisUtterance(text); u.lang=language; u.rate=rate
    const voices=this.getAvailableVoices(); u.voice=voices.find(v=>v.name===voiceId)||voices.find(v=>v.lang.startsWith(language.slice(0,2)))||null
    u.onboundary=e=>this.onBoundary(e.charIndex); u.onend=this.onEnd; speechSynthesis.speak(u); return true
  }
  pause(){ speechSynthesis.pause() } resume(){ speechSynthesis.resume() } stop(){ speechSynthesis.cancel() }
  getAvailableVoices(){ return this.supported()?speechSynthesis.getVoices():[] }
}
