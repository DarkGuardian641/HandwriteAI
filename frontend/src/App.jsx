import { useEffect, useMemo, useState } from 'react'
import {
  FileText,
  Upload,
  Download,
  Copy,
  Check,
  RefreshCw,
  ArrowRight,
  CheckCircle2,
  AlertCircle,
  X,
  Image as ImageIcon,
  PenTool
} from 'lucide-react'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const PIPELINE_STEPS = [
  { id: 1, label: 'Secure Upload URL', detail: 'Generating 300s upload signature' },
  { id: 2, label: 'Cloud Storage', detail: 'Streaming file directly to S3' },
  { id: 3, label: 'Processing Engine', detail: 'Rendering notebook PDF / extracting text' },
]

export default function App() {
  const [activeTab, setActiveTab] = useState('doc_to_handwrite')
  const [targetFormat, setTargetFormat] = useState('txt')
  const [file, setFile] = useState(null)
  const [isDragging, setIsDragging] = useState(false)
  const [loading, setLoading] = useState(false)
  const [currentStep, setCurrentStep] = useState(0)
  const [statusMessage, setStatusMessage] = useState('')
  const [result, setResult] = useState(null)
  const [editedText, setEditedText] = useState('')
  const [error, setError] = useState(null)
  const [copied, setCopied] = useState(false)

  const imagePreviewUrl = useMemo(() => {
    if (!file || !file.type.startsWith('image/')) return null
    return URL.createObjectURL(file)
  }, [file])

  useEffect(() => {
    return () => {
      if (imagePreviewUrl) URL.revokeObjectURL(imagePreviewUrl)
    }
  }, [imagePreviewUrl])

  const selectFile = (selected) => {
    if (!selected || loading) return
    const extension = selected.name.split('.').pop().toLowerCase()
    if (!['txt', 'docx', 'pdf', 'png', 'jpg', 'jpeg'].includes(extension)) {
      setError('Please select a PDF, DOCX, TXT, PNG, JPG or JPEG file.')
      return
    }
    setFile(selected)
    setResult(null)
    setEditedText('')
    setError(null)
    setCurrentStep(0)
  }

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      selectFile(e.target.files[0])
    }
    e.target.value = ''
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setIsDragging(false)
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      selectFile(e.dataTransfer.files[0])
    }
  }

  const switchTab = (tab) => {
    if (loading || tab === activeTab) return
    setActiveTab(tab)
    setFile(null)
    setResult(null)
    setEditedText('')
    setError(null)
    setCurrentStep(0)
  }

  const handleUploadAndProcess = async () => {
    if (loading) return
    if (!file) {
      setError('Please choose a file to upload.')
      return
    }

    setLoading(true)
    setError(null)
    setResult(null)

    try {
      setCurrentStep(1)
      setStatusMessage('Requesting secure S3 presigned URL...')
      const uploadUrlRes = await fetch(`${API_BASE_URL}/get-upload-url`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          filename: file.name,
          contentType: file.type || 'application/octet-stream',
        }),
      })

      if (!uploadUrlRes.ok) {
        throw new Error(`Failed to get upload URL: ${uploadUrlRes.statusText}`)
      }

      const { uploadUrl, objectKey } = await uploadUrlRes.json()

      setCurrentStep(2)
      setStatusMessage('Uploading directly to AWS S3 storage...')
      const s3UploadRes = await fetch(uploadUrl, {
        method: 'PUT',
        headers: {
          'Content-Type': file.type || 'application/octet-stream',
        },
        body: file,
      })

      if (!s3UploadRes.ok) {
        throw new Error('S3 file upload failed. Check CORS or bucket permissions.')
      }

      setCurrentStep(3)
      setStatusMessage(
        activeTab === 'doc_to_handwrite'
          ? 'Rendering ruled handwritten PDF...'
          : 'Running handwriting OCR pipeline...'
      )

      const processRes = await fetch(`${API_BASE_URL}/process`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          mode: activeTab,
          objectKey,
          targetFormat: activeTab === 'handwrite_to_text' ? targetFormat : undefined,
        }),
      })

      if (!processRes.ok) {
        const errData = await processRes.json().catch(() => ({}))
        const message = errData.details
          ? `${errData.error || 'Error'}: ${errData.details}`
          : (errData.error || `Processing failed: ${processRes.statusText}`)
        throw new Error(message)
      }

      const data = await processRes.json()
      setResult(data)
      setEditedText(data.recognizedText || '')
      setCurrentStep(4)
      setStatusMessage('Completed!')
    } catch (err) {
      console.error(err)
      setError(err.message || 'An error occurred during conversion.')
      setCurrentStep(0)
    } finally {
      setLoading(false)
    }
  }

  const handleCopyText = async () => {
    if (!editedText) return
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(editedText)
      } else {
        const field = document.createElement('textarea')
        field.value = editedText
        field.style.position = 'fixed'
        field.style.opacity = '0'
        document.body.appendChild(field)
        field.select()
        try {
          if (!document.execCommand('copy')) throw new Error('Copy unavailable')
        } finally {
          field.remove()
        }
      }
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      setError('Clipboard unavailable. Select the recognized text and copy it manually.')
    }
  }

  const handleDownloadEditedText = () => {
    const blob = new Blob([editedText], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    const baseName = file ? file.name.replace(/\.[^/.]+$/, '') : 'recognized_notes'
    link.href = url
    link.download = `${baseName}_text.txt`
    link.click()
    URL.revokeObjectURL(url)
  }

  const formatBytes = (bytes) => {
    if (!bytes) return '0 B'
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
  }

  const wordCount = editedText.trim() ? editedText.trim().split(/\s+/).length : 0
  const lineCount = editedText ? editedText.split(/\r?\n/).length : 0
  const resultMode = result?.mode || activeTab
  const isDocument = activeTab === 'doc_to_handwrite'

  const clearFile = () => {
    setFile(null)
    setResult(null)
    setEditedText('')
    setError(null)
    setCurrentStep(0)
  }

  return (
    <div className={`studio ${isDocument ? 'document-mode' : 'image-mode'}`}>
      {/* Topbar: Brand on Left, Tagline on Right */}
      <nav className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="brand-mark">
              <PenTool size={22} aria-hidden="true" />
            </div>
            <strong>Handwrite<span>AI</span></strong>
          </div>
          <div className="brand-tagline">
            <span>THE DIGITAL NOTEBOOK STUDIO</span>
          </div>
        </div>
      </nav>

      {/* Main Centered Content Shell */}
      <div className="page-shell">
        {/* Hero Section */}
        <header className="hero">
          <div className="hero-copy">
            <div className="eyebrow">
              <span className="tiny-star">✳</span> YOUR NOTES, REIMAGINED
            </div>
            <h1>
              From type to ink.<br />
              <em>And back again.</em>
            </h1>
            <p>
              Turn digital documents into ruled handwritten notebook pages, or extract clean, editable digital text from your handwritten notes.
            </p>
          </div>
          <div className="desk-art" aria-hidden="true">
            <div className="desk-dots" />
            <span className="doodle-star star-one">✳</span>
            <span className="doodle-star star-two">✦</span>
            <div className="illustration-typed">
              <span className="paper-tab">.DOC</span>
              <FileText size={23} />
              <b>Study notes</b>
              <i /><i /><i /><i />
            </div>
            <div className="illustration-note">
              <div className="tape" />
              <span className="paper-tab">.PDF</span>
              <span className="hand-title">hello, notes!</span>
              <span className="hand-line">A little ink,</span>
              <span className="hand-line">a lot of ideas.</span>
              <span className="hand-check">✓</span>
            </div>
            <div className="illustration-arrow">
              <ArrowRight size={24} />
            </div>
            <div className="pencil" />
            <div className="desk-caption">paper ↔ pixels</div>
          </div>
        </header>

        {/* Centered Workspace */}
        <div className="workspace-centered">
          <main className="workbench">
            {/* Mode Selector */}
            <div className="mode-selector" aria-label="Conversion mode">
              <button
                type="button"
                className={`mode-card doc-card ${isDocument ? 'selected' : ''}`}
                onClick={() => switchTab('doc_to_handwrite')}
                disabled={loading}
                aria-pressed={isDocument}
              >
                <span className="mode-icon"><FileText size={23} /></span>
                <span className="mode-copy">
                  <small>01 / WRITE IT</small>
                  <strong>Digital → Handwritten</strong>
                  <span>Docs, text, images to ruled notebook PDF</span>
                </span>
                <span className="mode-check">{isDocument && <Check size={13} />}</span>
              </button>

              <button
                type="button"
                className={`mode-card image-card ${!isDocument ? 'selected' : ''}`}
                onClick={() => switchTab('handwrite_to_text')}
                disabled={loading}
                aria-pressed={!isDocument}
              >
                <span className="mode-icon"><ImageIcon size={23} /></span>
                <span className="mode-copy">
                  <small>02 / READ IT</small>
                  <strong>Handwritten → Digital</strong>
                  <span>Notes to digital TXT, DOCX, or PDF</span>
                </span>
                <span className="mode-check">{!isDocument && <Check size={13} />}</span>
              </button>
            </div>

            {/* Upload Area Card */}
            <section className="upload-card" aria-busy={loading}>
              <div className="upload-heading">
                <div>
                  <span className="section-kicker">STEP 01</span>
                  <h3>{isDocument ? 'Add your document or image' : 'Add your handwritten note'}</h3>
                </div>
                <span className="format-tag">
                  {isDocument ? 'PDF · DOCX · TXT · PNG · JPG' : 'PNG · JPG · JPEG · PDF'}
                </span>
              </div>

              <div
                className={`dropzone ${isDragging ? 'dragging' : ''} ${file ? 'has-file' : ''} ${loading ? 'locked' : ''}`}
                onDragOver={(e) => {
                  e.preventDefault()
                  if (!loading) setIsDragging(true)
                }}
                onDragLeave={() => setIsDragging(false)}
                onDrop={handleDrop}
              >
                <input
                  type="file"
                  aria-label="Choose a file for conversion"
                  onChange={handleFileChange}
                  disabled={loading}
                  accept=".txt,.docx,.pdf,.png,.jpg,.jpeg"
                />
                <span className="upload-icon">
                  <Upload size={27} strokeWidth={1.8} />
                </span>
                <strong>{file ? 'Your file is ready!' : 'Drop your file here'}</strong>
                <span className="drop-subtitle">
                  {file ? file.name : <>or <span className="browse-btn-badge">Browse files</span> from your device</>}
                </span>
                <small>
                  {isDocument
                    ? 'Upload any document (PDF, Word, TXT) or text screenshot/image to render ruled notebook pages.'
                    : 'Upload a clear photograph or scan of your handwritten notes.'}
                </small>
              </div>

              {/* Format selection for READ IT mode */}
              {!isDocument && (
                <div className="output-format-selector">
                  <span className="format-selector-label">Choose output format:</span>
                  <div className="format-pills">
                    {[
                      { key: 'txt', label: 'Plain Text (.txt)' },
                      { key: 'docx', label: 'Word Document (.docx)' },
                      { key: 'pdf', label: 'Digital Document (.pdf)' },
                    ].map((fmt) => (
                      <button
                        key={fmt.key}
                        type="button"
                        className={`format-pill ${targetFormat === fmt.key ? 'active' : ''}`}
                        onClick={() => setTargetFormat(fmt.key)}
                        disabled={loading}
                      >
                        {fmt.label}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {file && (
                <div className="file-chip">
                  {imagePreviewUrl ? (
                    <img src={imagePreviewUrl} alt="Selected handwriting preview" />
                  ) : (
                    <span className="file-icon"><FileText size={22} /></span>
                  )}
                  <div className="file-info">
                    <strong title={file.name}>{file.name}</strong>
                    <small>{formatBytes(file.size)} · Ready to convert</small>
                  </div>
                  <button
                    type="button"
                    className="icon-button"
                    title="Remove selected file"
                    aria-label="Remove selected file"
                    onClick={clearFile}
                    disabled={loading}
                  >
                    <X size={19} />
                  </button>
                </div>
              )}

              {/* Action Area */}
              <div className="action-area">
                <div>
                  <span className="section-kicker">STEP 02</span>
                  <p>{isDocument ? 'Create a handwritten PDF' : 'Recognize and edit your text'}</p>
                </div>
                <button
                  type="button"
                  className="convert-button"
                  onClick={handleUploadAndProcess}
                  disabled={!file || loading}
                >
                  {loading ? (
                    <>
                      <RefreshCw className="spin" size={18} />
                      <span>{statusMessage}</span>
                    </>
                  ) : (
                    <>
                      <span>{isDocument ? 'Convert to handwriting' : 'Extract digital text'}</span>
                      <ArrowRight size={19} />
                    </>
                  )}
                </button>
              </div>

              {/* Step Progress indicators */}
              {(loading || currentStep > 0) && (
                <div className="progress-list" role="status" aria-label="Conversion progress">
                  {PIPELINE_STEPS.map((step) => {
                    const done = currentStep > step.id
                    const active = currentStep === step.id && loading
                    return (
                      <div
                        key={step.id}
                        className={`progress-item ${done ? 'done' : active ? 'active' : ''}`}
                      >
                        <span className="progress-icon">
                          {done ? (
                            <Check size={15} />
                          ) : active ? (
                            <RefreshCw size={15} className="spin" />
                          ) : (
                            step.id
                          )}
                        </span>
                        <div>
                          <strong>{step.label}</strong>
                          <small>{step.detail}</small>
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}

              {error && (
                <div className="error-box" role="alert">
                  <AlertCircle size={20} />
                  <div>
                    <strong>Something needs your attention</strong>
                    <p>{error}</p>
                  </div>
                </div>
              )}
            </section>

            {/* Results Section */}
            {result && (
              <section className="result-card">
                <div className="result-head">
                  <div>
                    <span className="section-kicker">STEP 03 / YOUR RESULT</span>
                    <h3>
                      <CheckCircle2 size={23} /> Conversion complete
                    </h3>
                  </div>
                  {result.downloadUrl && (
                    <a
                      className="download-button"
                      href={result.downloadUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      <Download size={17} />
                      {resultMode === 'doc_to_handwrite'
                        ? 'Download Handwritten PDF'
                        : `Download ${result.targetFormat ? result.targetFormat.toUpperCase() : 'TXT'}`}
                    </a>
                  )}
                </div>

                {resultMode === 'doc_to_handwrite' && (
                  <div className="result-content">
                    <div className="preview-label">
                      <strong>Notebook preview</strong>
                      <span>Text snippet · formatted in handwritten style</span>
                    </div>
                    {result.previewText && (
                      <div className="notebook-preview">{result.previewText}</div>
                    )}
                  </div>
                )}

                {resultMode === 'handwrite_to_text' && (
                  <div className="result-content">
                    <div className="editor-toolbar">
                      <div>
                        <strong>Recognized text</strong>
                        <small>{wordCount} words · {lineCount} lines</small>
                      </div>
                      <div className="editor-actions">
                        <button
                          type="button"
                          className="small-button"
                          onClick={handleDownloadEditedText}
                        >
                          <Download size={15} /> Save edited TXT
                        </button>
                        <button
                          type="button"
                          className="small-button"
                          onClick={handleCopyText}
                          disabled={!editedText}
                        >
                          {copied ? <Check size={15} /> : <Copy size={15} />}
                          {copied ? 'Copied!' : 'Copy text'}
                        </button>
                      </div>
                    </div>

                    <div className={`editor-grid ${imagePreviewUrl ? 'with-image' : ''}`}>
                      {imagePreviewUrl && (
                        <div className="source-preview">
                          <span><ImageIcon size={14} /> SOURCE IMAGE</span>
                          <img src={imagePreviewUrl} alt="Original handwritten note" />
                        </div>
                      )}
                      <textarea
                        aria-label="Recognized editable text"
                        rows={8}
                        value={editedText}
                        onChange={(e) => setEditedText(e.target.value)}
                        placeholder="Recognized text will appear here..."
                      />
                    </div>
                  </div>
                )}
              </section>
            )}
          </main>
        </div>
      </div>
    </div>
  )
}
