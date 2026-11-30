import { useEffect, useRef, useState } from 'react'
import { StopIcon, VideoIcon } from './icons.jsx'

export const MAX_SECONDS = 60
const MAX_BYTES = 50 * 1024 * 1024
const FILE_TYPES = ['video/webm', 'video/mp4', 'video/quicktime']

// Length of a video file in seconds, or null when the browser cannot tell.
function duration(file) {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file)
    const probe = document.createElement('video')
    const done = (seconds) => {
      clearTimeout(timer)
      URL.revokeObjectURL(url)
      resolve(seconds)
    }
    const timer = setTimeout(() => done(null), 3000)
    probe.preload = 'metadata'
    probe.onloadedmetadata = () => done(Number.isFinite(probe.duration) ? probe.duration : null)
    probe.onerror = () => done(null)
    probe.src = url
  })
}

// Records with the camera, or takes a file. Reports the chosen video through onChange.
export default function VideoEvidence({ video, onChange, onRecording, controller }) {
  const [recording, setRecording] = useState(false)
  const [starting, setStarting] = useState(false)
  const [seconds, setSeconds] = useState(0)
  const [withSound, setWithSound] = useState(true)
  const [problem, setProblem] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const live = useRef(null)
  const session = useRef(null)
  const mounted = useRef(true)
  const waiting = useRef(null)

  // Lets hands-free mode end a recording and receive the file.
  if (controller) {
    controller.current = () => {
      const recorder = session.current?.recorder
      if (recorder?.state !== 'recording') return Promise.resolve(null)
      return new Promise((resolve) => {
        waiting.current = resolve
        recorder.stop()
      })
    }
  }

  useEffect(() => {
    if (!video) return setPreviewUrl(null)
    const url = URL.createObjectURL(video)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [video])

  // Leaving the screen must switch the camera off.
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
      session.current?.release()
    }
  }, [])

  async function start() {
    setProblem(null)
    onChange(null)
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setProblem('This browser cannot record. Upload a video file instead.')
      return
    }
    setStarting(true)
    let stream
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'environment', width: { ideal: 1280 } },
        audio: withSound,
      })
    } catch {
      setProblem('Camera is not available or was blocked. Upload a video file instead.')
      setStarting(false)
      return
    }
    const release = () => stream.getTracks().forEach((track) => track.stop())
    if (!mounted.current) return release()

    try {
      const mimeType = ['video/webm;codecs=vp8', 'video/webm', 'video/mp4'].find((type) =>
        MediaRecorder.isTypeSupported(type),
      )
      const recorder = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 1_500_000 })
      const chunks = []
      let elapsed = 0
      const timer = setInterval(() => {
        elapsed += 1
        setSeconds(elapsed)
        if (elapsed >= MAX_SECONDS && recorder.state === 'recording') recorder.stop()
      }, 1000)
      session.current = {
        recorder,
        release: () => {
          clearInterval(timer)
          release()
        },
      }
      recorder.ondataavailable = (event) => event.data.size && chunks.push(event.data)
      recorder.onstop = () => {
        session.current.release()
        if (!mounted.current) return
        const type = (recorder.mimeType || mimeType).split(';')[0]
        const file = new File(chunks, `evidence.${type === 'video/mp4' ? 'mp4' : 'webm'}`, { type })
        onChange(file)
        waiting.current?.(file)
        waiting.current = null
        setRecording(false)
        onRecording(false)
      }
      live.current.srcObject = stream
      recorder.start(1000)
      setSeconds(0)
      setRecording(true)
      onRecording(true)
    } catch {
      release()
      setProblem('Recording could not start. Upload a video file instead.')
    } finally {
      setStarting(false)
    }
  }

  async function pick(event) {
    const file = event.target.files[0]
    event.target.value = '' // allow picking the same file again
    if (!file) return
    setProblem(null)
    if (!FILE_TYPES.includes(file.type)) return setProblem('Choose a WebM, MP4 or MOV video.')
    if (file.size > MAX_BYTES) return setProblem('The video is larger than 50 MB.')
    const length = await duration(file)
    if (length > MAX_SECONDS + 1) return setProblem('The video is longer than 60 seconds.')
    onChange(file)
  }

  return (
    <fieldset>
      <legend>
        <span className="num">3</span>Video evidence <small>optional, up to 60 seconds</small>
      </legend>
      <p className="muted hint">Saved on this computer as proof. It is not analysed.</p>

      <video ref={live} className="evidence" autoPlay muted playsInline hidden={!recording} />
      {recording ? (
        <button type="button" className="recording" onClick={() => session.current.recorder.stop()}>
          <StopIcon />
          Stop video ({seconds}s / {MAX_SECONDS}s)
        </button>
      ) : (
        <>
          <button type="button" className="wide" onClick={start} disabled={starting}>
            <VideoIcon />
            {starting ? 'Opening camera…' : video ? 'Record again' : 'Record video'}
          </button>
          <label className="check">
            <input type="checkbox" checked={withSound} onChange={(e) => setWithSound(e.target.checked)} />
            Record sound too (untick if voice input stops working)
          </label>
          <label className="file">
            Or upload a video
            <input type="file" accept={FILE_TYPES.join(',')} onChange={pick} />
          </label>
        </>
      )}

      {previewUrl && !recording && (
        <>
          <video className="evidence" src={previewUrl} controls playsInline />
          <button type="button" className="wide" onClick={() => onChange(null)}>
            Remove video
          </button>
        </>
      )}
      {problem && (
        <p role="alert" className="note note-error">
          {problem}
        </p>
      )}
    </fieldset>
  )
}

export function SavedVideo({ inspection }) {
  if (!inspection.video_path) return <p className="muted hint">No video saved.</p>
  return (
    <figure>
      <video
        className="evidence"
        src={`/api/inspections/${inspection.id}/video`}
        controls
        playsInline
        preload="metadata"
      />
      <figcaption className="muted hint">Video evidence. Not analysed.</figcaption>
    </figure>
  )
}
