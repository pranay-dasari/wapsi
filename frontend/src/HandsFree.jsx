import { useEffect, useRef, useState } from 'react'
import { beforeCheck, saysNextOrder } from './commands.js'
import { MicIcon, StopIcon } from './icons.jsx'
import { readBack } from './labels.js'
import { stopListening } from './MicButton.jsx'
import { recognitionClass, speak, spokenOrderId, stopSpeaking } from './speech.js'

const PROMPTS = {
  'hi-IN': {
    order: 'ऑर्डर नंबर बोलिए.',
    inspect: (name) => `${name}. जाँच बताइए, फिर चेक करो बोलिए.`,
    unknown: 'ऑर्डर नहीं मिला. नंबर फिर से बोलिए.',
    approved: 'यह ऑर्डर पहले ही मंज़ूर है. दूसरा नंबर बोलिए.',
    empty: 'पहले बताइए कि क्या दिख रहा है.',
    decided: 'यह फ़ैसला हो चुका है. नेक्स्ट ऑर्डर बोलिए.',
    failed: 'सेव नहीं हुआ. स्क्रीन देखिए.',
    then: 'सुधार बोलिए, या स्क्रीन पर मंज़ूर करें.',
  },
  'en-IN': {
    order: 'Say the order number.',
    inspect: (name) => `${name}. Describe it, then say check karo.`,
    unknown: 'Order not found. Say the number again.',
    approved: 'That order is already approved. Say another number.',
    empty: 'First say what you see.',
    decided: 'This one is decided. Say next order.',
    failed: 'It was not saved. Check the screen.',
    then: 'Say a correction, or tap approve.',
  },
}

const HINTS = {
  order: 'Say the order number, for example “order one zero one”.',
  inspect: 'Describe the item, then say “check karo” (or “done”).',
  review: 'Say a correction, or “next order”. Approve and Reject are taps.',
}

const FATAL = ['not-allowed', 'service-not-allowed', 'audio-capture', 'network', 'language-not-supported']

// One tap, then everything up to Approve is done by voice.
export default function HandsFree(props) {
  const [active, setActive] = useState(false)
  const [step, setStep] = useState('order')
  const [status, setStatus] = useState('')
  const [problem, setProblem] = useState(null)
  // Speech callbacks outlive renders, so they read the latest values from refs.
  const latest = useRef(props)
  latest.current = props
  const run = useRef({ on: false, paused: false, turn: 0, step: 'order', text: '', orderId: '', recordId: null })
  const recognition = useRef(null)

  const go = (next) => {
    run.current.step = next
    setStep(next)
  }

  function listen() {
    const state = run.current
    if (!state.on || state.paused || recognition.current) return
    const Recognition = recognitionClass()
    const session = new Recognition()
    session.lang = latest.current.lang
    session.continuous = true
    session.interimResults = true
    session.onresult = (event) => {
      let pending = ''
      for (let i = event.resultIndex ?? 0; i < event.results.length; i += 1) {
        const result = event.results[i]
        if (!result.isFinal) pending += result[0].transcript
        else if (!state.paused) hear(result[0].transcript.trim())
      }
      setStatus(pending ? `Hearing: ${pending}` : '')
    }
    session.onerror = (event) => {
      if (FATAL.includes(event.error)) {
        stop()
        setProblem(`Voice stopped (${event.error}). Use the buttons or type.`)
      }
    }
    // Chrome ends a session after a silence: start again while the mode is on.
    session.onend = () => {
      if (recognition.current !== session) return
      recognition.current = null
      setTimeout(listen, 300)
    }
    recognition.current = session
    try {
      session.start()
    } catch {
      recognition.current = null
      setTimeout(listen, 800)
    }
  }

  function deafen() {
    const session = recognition.current
    recognition.current = null
    session?.abort()
  }

  // Speak with the mic off, so the app never hears itself.
  function say(text) {
    const state = run.current
    state.paused = true
    deafen()
    setStatus('Speaking…')
    state.turn += 1
    const turn = state.turn
    // Only the newest prompt may reopen the mic: cancelling an older one also ends it.
    const resume = () => {
      if (turn !== state.turn || !state.paused) return
      state.paused = false
      setStatus('')
      listen()
    }
    speak(text, latest.current.lang, () => setTimeout(resume, 300))
    setTimeout(resume, 2500 + text.length * 110) // in case the voice never reports its end
  }

  const prompts = () => PROMPTS[latest.current.lang]

  function startInspecting(orderId) {
    const order = latest.current.orders.find((item) => item.id === orderId)
    run.current.orderId = orderId
    run.current.text = ''
    latest.current.setOrderId(orderId)
    latest.current.setTranscript('')
    go('inspect')
    say(prompts().inspect(order.product))
  }

  function nextOrder() {
    Object.assign(run.current, { text: '', orderId: '', recordId: null })
    latest.current.setOrderId('')
    latest.current.setTranscript('')
    go('order')
    say(prompts().order)
  }

  async function submit(work) {
    run.current.paused = true
    run.current.turn += 1
    deafen()
    setStatus('Checking…')
    try {
      const record = await work()
      run.current.recordId = record.id
      go('review')
      say(`${readBack(record, latest.current.lang)} ${prompts().then}`)
    } catch (error) {
      setProblem(error.message)
      say(prompts().failed)
    }
  }

  function hear(utterance) {
    const state = run.current
    const { orders, approved, inspections } = latest.current
    if (!state.on || !utterance) return
    setProblem(null)

    if (saysNextOrder(utterance)) return nextOrder()

    if (state.step === 'order') {
      const orderId = spokenOrderId(utterance)
      if (!orders.some((item) => item.id === orderId)) return say(prompts().unknown)
      if (approved.has(orderId)) return say(prompts().approved)
      return startInspecting(orderId)
    }

    if (state.step === 'inspect') {
      const before = beforeCheck(utterance)
      state.text = `${state.text} ${before ?? utterance}`.trim().slice(0, 2000)
      latest.current.setTranscript(state.text)
      if (before === null) return
      if (!state.text) return say(prompts().empty)
      return submit(() => latest.current.create(state.orderId, state.text))
    }

    const record = inspections.find((item) => item.id === state.recordId)
    if (record?.status !== 'proposed') return say(prompts().decided)
    return submit(() => latest.current.correct(record.id, utterance.slice(0, 500)))
  }

  function start() {
    stopListening()
    stopSpeaking()
    setProblem(null)
    Object.assign(run.current, { on: true, paused: false, recordId: null })
    setActive(true)
    latest.current.onActive(true)
    // An order already tapped is kept.
    const chosen = latest.current.orders.find((item) => item.id === latest.current.orderId)
    if (chosen && !latest.current.approved.has(chosen.id)) startInspecting(chosen.id)
    else nextOrder()
  }

  function stop() {
    run.current.on = false
    deafen()
    stopSpeaking()
    setActive(false)
    setStatus('')
    latest.current.onActive(false)
  }

  useEffect(
    () => () => {
      run.current.on = false
      recognition.current?.abort()
    },
    [],
  )

  // A new language needs a new recognition session.
  useEffect(() => {
    if (run.current.on) deafen()
    listen()
  }, [props.lang])

  if (!recognitionClass()) return null

  return (
    <div className={active ? 'handsfree handsfree-on' : 'handsfree'}>
      <button type="button" onClick={active ? stop : start}>
        {active ? <StopIcon /> : <MicIcon />}
        {active ? 'Stop hands-free' : 'Start hands-free'}
      </button>
      <p className="hint" role="status">
        {active ? HINTS[step] : 'One tap, then talk. Approve and Reject stay as taps.'}
      </p>
      {active && <p className="hint muted">{status || 'Listening…'}</p>}
      {problem && <p className="hint note-error">{problem}</p>}
    </div>
  )
}
