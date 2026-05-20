/**
 * App.jsx
 * 
 * Excel構成表からCreoモデルツリーを自動構築・パラメータ設定を行うWeb UI。
 * 仕様更新:
 * 1. Creo起動コマンドのI/F（UIおよびFastAPI API）を追加し、Creoson経由でCreo Parametricを直接起動・制御可能。
 * 2. CreosonおよびCreo本体の二重接続ステータス（接続済/未接続）を自動検知し、5秒ごとに自動ポーリングしてリアルタイムで視覚表示。
 * 3. パラメータマッピングUIを改行区切りのテキストエリア形式（コピペ対応）に変更。
 * 4. localStorageによる設定（接続先、テンプレートパス、材料フォルダ、起動コマンド、マッピング辞書テキスト）の自動保存・ロード機能。
 */

import { useState, useEffect, useRef } from 'react'
import {
  Menu,
  X,
  Settings,
  FolderOpen,
  FileSpreadsheet,
  Play,
  CheckCircle,
  AlertTriangle,
  Plus,
  Trash2,
  Cpu,
  Database,
  FileCode,
  Package,
  Layers,
  ArrowRight,
  Info,
  Loader2,
  Terminal,
  Zap
} from 'lucide-react'
import './App.css'

// APIのベースURL（FastAPIデフォルトポート）
const API_BASE_URL = 'http://localhost:8000'

function App() {
  // --- 状態管理 ---
  // 設定情報 (localStorageからロード、未設定時はデフォルト値)
  const [host, setHost] = useState(() => localStorage.getItem('creo_host') || 'localhost')
  const [port, setPort] = useState(() => Number(localStorage.getItem('creo_port')) || 9056)
  
  // Creo起動コマンド設定 (Mac用のデフォルトプレースホルダー、またはWindowsのデフォルトを想定)
  const [creoCommand, setCreoCommand] = useState(
    () => localStorage.getItem('creo_command') || 'C:\\ptc\\Creo 9.0.0.0\\Parametric\\bin\\parametric.bat'
  )
  
  const [templatePrt, setTemplatePrt] = useState(
    () => localStorage.getItem('creo_template_prt') || '/Users/mine/000_work/Agent_Skills/tests/test_data/templates/template.prt'
  )
  const [templateAsm, setTemplateAsm] = useState(
    () => localStorage.getItem('creo_template_asm') || '/Users/mine/000_work/Agent_Skills/tests/test_data/templates/template.asm'
  )
  const [materialDir, setMaterialDir] = useState(
    () => localStorage.getItem('creo_material_dir') || '/Users/mine/000_work/Agent_Skills/tests/test_data/materials'
  )
  
  // パラメータマッピング (テキストエリア形式: 改行区切りの "Excel名:Creo名")
  const [mappingText, setMappingText] = useState(() => {
    const saved = localStorage.getItem('creo_mapping_text')
    return saved !== null ? saved : "Description_JA:DESCRIPTION\nDesigner:DESIGNER\nCost:COST"
  })

  // 接続ステータス
  const [creosonConnected, setCreosonConnected] = useState(false)
  const [creoConnected, setCreoConnected] = useState(false)
  const [isCheckingStatus, setIsCheckingStatus] = useState(false)
  const [isStartingCreo, setIsStartingCreo] = useState(false)

  // UI・実行状態
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [dragOver, setDragOver] = useState(false)
  const [file, setFile] = useState(null)
  const [nodes, setNodes] = useState([])
  
  // ローディング・実行状態
  const [isLoading, setIsLoading] = useState(false)
  const [isExecuting, setIsExecuting] = useState(false)
  const [execLogs, setExecLogs] = useState([])
  const [progress, setProgress] = useState(0)
  const [execStatus, setExecStatus] = useState('idle') // 'idle' | 'running' | 'success' | 'error'
  const [errorMessage, setErrorMessage] = useState('')

  const fileInputRef = useRef(null)
  const consoleEndRef = useRef(null)

  // 設定変更時のlocalStorageへの自動保存
  useEffect(() => {
    localStorage.setItem('creo_host', host)
  }, [host])
  useEffect(() => {
    localStorage.setItem('creo_port', port.toString())
  }, [port])
  useEffect(() => {
    localStorage.setItem('creo_command', creoCommand)
  }, [creoCommand])
  useEffect(() => {
    localStorage.setItem('creo_template_prt', templatePrt)
  }, [templatePrt])
  useEffect(() => {
    localStorage.setItem('creo_template_asm', templateAsm)
  }, [templateAsm])
  useEffect(() => {
    localStorage.setItem('creo_material_dir', materialDir)
  }, [materialDir])
  useEffect(() => {
    localStorage.setItem('creo_mapping_text', mappingText)
  }, [mappingText])

  // ログ更新時に自動でコンソール最下部にスクロール
  useEffect(() => {
    if (consoleEndRef.current) {
      consoleEndRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [execLogs])

  // --- 二重接続ステータスチェック処理 ---
  const checkConnectionStatus = async () => {
    setIsCheckingStatus(true)
    try {
      const response = await fetch(`${API_BASE_URL}/api/creo/status?host=${host}&port=${port}`)
      if (response.ok) {
        const data = await response.json()
        setCreosonConnected(data.creoson_connected)
        setCreoConnected(data.creo_connected)
      } else {
        setCreosonConnected(false)
        setCreoConnected(false)
      }
    } catch (err) {
      console.error("Status check failed:", err)
      setCreosonConnected(false)
      setCreoConnected(false)
    } finally {
      setIsCheckingStatus(false)
    }
  }

  // 初回ロード時および5秒ごとの自動ステータスポーリング
  useEffect(() => {
    checkConnectionStatus()
    const timer = setInterval(() => {
      checkConnectionStatus()
    }, 5000)
    return () => clearInterval(timer)
  }, [host, port])

  // --- Creo 起動指示 ---
  const startCreoCAD = async () => {
    if (!creoCommand.trim()) {
      alert("Creo起動コマンドを入力してください。")
      return
    }
    
    setIsStartingCreo(true)
    addLogEntry('header', '=== Creo Parametric 起動コマンド送信 ===')
    addLogEntry('info', `起動コマンド: ${creoCommand}`)
    addLogEntry('info', `送信先Creosonサーバー: ${host}:${port}`)

    try {
      const response = await fetch(`${API_BASE_URL}/api/creo/start`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          command: creoCommand,
          host: host,
          port: port
        })
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'Creoの起動指示に失敗しました。')
      }

      const result = await response.json()
      addLogEntry('success', `[起動制御] ${result.message}`)
      addLogEntry('info', 'CAD本体の接続待機中です。数秒後に自動ステータスが更新されます。')
      
      // 即座に接続状況チェックをトリガー
      setTimeout(() => {
        checkConnectionStatus()
      }, 3000)

    } catch (err) {
      console.error(err)
      addLogEntry('error', `[起動制御エラー] ${err.message}`)
      alert(err.message)
    } finally {
      setIsStartingCreo(false)
    }
  }

  // --- ハンドラー ---
  // ドラッグ＆ドロップ制御
  const handleDragOver = (e) => {
    e.preventDefault()
    setDragOver(true)
  }

  const handleDragLeave = () => {
    setDragOver(false)
  }

  const handleDrop = async (e) => {
    e.preventDefault()
    setDragOver(false)
    const files = e.dataTransfer.files
    if (files.length > 0) {
      await processSelectedFile(files[0])
    }
  }

  const handleFileSelect = async (e) => {
    const files = e.target.files
    if (files.length > 0) {
      await processSelectedFile(files[0])
    }
  }

  const handleUploadBoxClick = () => {
    if (fileInputRef.current) {
      fileInputRef.current.click()
    }
  }

  // ファイルが選択されたらバックエンドのプレビューAPIを呼び出す
  const processSelectedFile = async (selectedFile) => {
    if (!selectedFile.name.endsWith('.xlsx') && !selectedFile.name.endsWith('.xls')) {
      alert('Excelファイル (.xlsx または .xls) のみアップロード可能です。')
      return
    }

    setFile(selectedFile)
    setIsLoading(true)
    setNodes([])
    setExecStatus('idle')
    setExecLogs([])
    setProgress(0)

    const formData = new FormData()
    formData.append('file', selectedFile)

    try {
      const response = await fetch(`${API_BASE_URL}/api/preview`, {
        method: 'POST',
        body: formData,
      })

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'プレビューの取得に失敗しました。')
      }

      const data = await response.json()
      setNodes(data)
      addLogEntry('info', `Excelファイルを解析しました: ${selectedFile.name} (${data.length} 個の要素を検出)`)
    } catch (err) {
      console.error(err)
      alert(err.message)
      setFile(null)
    } finally {
      setIsLoading(false)
    }
  }

  // ファイルのクリア
  const clearFile = () => {
    setFile(null)
    setNodes([])
    setExecStatus('idle')
    setExecLogs([])
    setProgress(0)
    if (fileInputRef.current) {
      fileInputRef.current.value = ''
    }
  }

  // コンソール用ログ追加関数
  const addLogEntry = (type, message) => {
    const time = new Date().toLocaleTimeString()
    setExecLogs((prev) => [...prev, { type, message, time }])
  }

  // Creo生成の実行
  const executeGeneration = async () => {
    if (nodes.length === 0) return

    setIsExecuting(true)
    setExecStatus('running')
    setProgress(5)
    setExecLogs([])
    setErrorMessage('')

    addLogEntry('header', '=== Creo モデルツリー自動構築処理 開始 ===')
    addLogEntry('info', `接続先: ${host}:${port}`)
    addLogEntry('info', `パーツテンプレート: ${templatePrt}`)
    addLogEntry('info', `アセンブリテンプレート: ${templateAsm}`)
    addLogEntry('info', `材料ディレクトリ: ${materialDir}`)

    // テキストエリアの改行区切りテキストからマッピングオブジェクト（辞書）を構築
    const mappingDict = {}
    mappingText.split('\n').forEach((line) => {
      const trimmed = line.trim()
      if (!trimmed) return
      const parts = trimmed.split(':')
      if (parts.length >= 2) {
        const key = parts[0].trim()
        const val = parts.slice(1).join(':').trim() // コロンが複数含まれる場合も考慮して結合
        if (key && val) {
          mappingDict[key] = val
        }
      }
    })

    try {
      // 送信準備
      addLogEntry('info', 'Creopyson サーバーに接続を試みています...')
      setProgress(15)

      const requestBody = {
        host,
        port,
        template_prt: templatePrt,
        template_asm: templateAsm,
        material_dir: materialDir,
        mapping: mappingDict,
        nodes: nodes
      }

      // API実行
      const response = await fetch(`${API_BASE_URL}/api/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(requestBody),
      })

      setProgress(60)

      if (!response.ok) {
        const errorData = await response.json()
        throw new Error(errorData.detail || 'モデルツリーの生成中にエラーが発生しました。')
      }

      const result = await response.json()
      
      // 結果ログを順次コンソールに書き出す
      setProgress(90)
      
      if (result.logs && Array.isArray(result.logs)) {
        result.logs.forEach((log) => {
          if (log.step === 'create_model') {
            addLogEntry(
              log.success ? 'success' : 'error',
              `[モデル生成] ${log.name} のコピー作成: ${log.success ? '成功' : '失敗'}`
            )
          } else if (log.step === 'set_parameters') {
            addLogEntry(
              log.success ? 'success' : 'warning',
              `[属性設定] ${log.name} へのパラメータ適用: ${log.success ? '成功' : '一部失敗またはパラメータなし'}`
            )
          } else if (log.step === 'apply_material') {
            addLogEntry(
              log.success ? 'success' : 'warning',
              `[材料割当] ${log.name} に材料「${log.material}」を適用: ${log.success ? '成功' : '失敗'}`
            )
          } else if (log.step === 'assemble') {
            addLogEntry(
              log.success ? 'success' : 'error',
              `[アセンブル] ${log.child} ➡ ${log.parent} への組み立て: ${log.success ? '成功' : '失敗'}`
            )
          }
        })
      }

      setProgress(100)
      setExecStatus('success')
      addLogEntry('header', '=== 処理が正常に完了しました ===')
      addLogEntry('success', result.message)

    } catch (err) {
      console.error(err)
      setProgress(100)
      setExecStatus('error')
      setErrorMessage(err.message)
      addLogEntry('header', '=== 処理がエラーにより中断されました ===')
      addLogEntry('error', `エラー詳細: ${err.message}`)
    } finally {
      setIsExecuting(false)
      checkConnectionStatus() // 実行後のステータス更新
    }
  }

  // --- ツリービューのノードインデント計算 ---
  const renderTreeNodes = () => {
    if (nodes.length === 0) return null

    return nodes.map((node, idx) => {
      const isLastChild = isNodeLastChild(node, idx)
      const indentElements = []

      // レベルに応じたインデント線の追加
      for (let i = 0; i < node.level; i++) {
        const isLast = i === node.level - 1 && isLastChild
        indentElements.push(
          <div
            key={i}
            className={`indent-line ${isLast ? 'last-child' : ''}`}
          />
        )
      }

      const paramCount = Object.keys(node.raw_params || {}).length

      return (
        <div key={idx} className="tree-node animate-fade-in" style={{ animationDelay: `${idx * 0.05}s` }}>
          <div className="tree-node-row">
            {indentElements}
            
            {node.is_assembly ? (
              <Layers className="node-icon asm" size={18} />
            ) : (
              <Package className="node-icon prt" size={18} />
            )}

            <span className="node-name">{node.name}</span>

            <div className="node-badges">
              {node.is_assembly ? (
                <span className="badge asm">Assembly</span>
              ) : (
                <span className="badge prt">Part</span>
              )}
              
              {node.material && (
                <span className="badge badge-material" title="適用材料">
                  {node.material}
                </span>
              )}

              {paramCount > 0 && (
                <span className="badge badge-param-count" title="設定されるパラメータ数">
                  {paramCount} Params
                </span>
              )}

              {/* パラメータのホバー時詳細表示用ボタン */}
              {paramCount > 0 && (
                <div className="param-tooltip-wrapper group relative cursor-pointer text-text-muted hover:text-text-primary">
                  <Info size={14} className="ml-1" />
                  <div className="absolute bottom-full right-0 mb-2 w-64 hidden group-hover:block z-20 glass rounded-lg p-3 shadow-2xl text-left">
                    <h5 className="text-xs font-bold border-b border-border-light pb-1 mb-1.5 text-primary">設定パラメータ</h5>
                    <div className="param-tooltip-content">
                      {Object.entries(node.raw_params).map(([k, v]) => (
                        <div key={k} className="tooltip-param-row">
                          <span className="tooltip-param-key">{k}</span>
                          <span className="tooltip-param-val">{v}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )
    })
  }

  // 指定されたノードが同じ親を持つグループの最後の子であるかどうかを判定
  const isNodeLastChild = (node, idx) => {
    if (!node.parent) return false
    for (let i = idx + 1; i < nodes.length; i++) {
      if (nodes[i].parent === node.parent) {
        return false
      }
    }
    return true
  }

  return (
    <div className="app-container">
      {/* ヘッダー */}
      <header className="app-header glass">
        <div className="header-left">
          <button
            className="menu-button"
            onClick={() => setSidebarOpen(true)}
            title="設定メニューを開く"
          >
            <Menu size={20} />
          </button>
          
          <div className="app-title-group">
            <Cpu className="app-logo-icon" size={24} />
            <h1 className="app-title">Creo Model Tree Generator</h1>
          </div>
        </div>

        <div className="header-right">
          {/* 二重ステータスバッジのコンテナ */}
          <div className="connection-badges-container">
            <div
              className={`connection-badge ${creosonConnected ? '' : 'disconnected'}`}
              title={creosonConnected ? "Creoson APIサーバーに正常に接続しています" : "Creosonサーバーが起動していないか接続できません"}
            >
              <Database size={13} />
              <span>Creoson: {creosonConnected ? '接続済' : '切断'}</span>
            </div>
            <div
              className={`connection-badge ${creoConnected ? '' : 'disconnected'}`}
              title={creoConnected ? "Creo Parametric CAD本体と接続が完了しています" : "Creo CAD本体が起動していないか接続されていません"}
            >
              <Zap size={13} />
              <span>Creo CAD: {creoConnected ? '接続済' : '未接続'}</span>
            </div>
          </div>
        </div>
      </header>

      {/* 設定サイドバー (ハンバーガーメニュー) */}
      <div
        className={`sidebar-overlay ${sidebarOpen ? 'active' : ''}`}
        onClick={() => setSidebarOpen(false)}
      />

      <aside className={`sidebar glass ${sidebarOpen ? 'active' : ''}`}>
        <div className="sidebar-header">
          <h2 className="panel-title">
            <Settings size={20} />
            環境設定
          </h2>
          <button
            className="sidebar-close-button"
            onClick={() => setSidebarOpen(false)}
          >
            <X size={20} />
          </button>
        </div>

        <div className="sidebar-content">
          {/* Creo通信設定 */}
          <div className="setting-card">
            <h3>
              <Database size={16} />
              Creo接続先
            </h3>
            <div className="input-group">
              <label>ホスト名 / IPアドレス</label>
              <input
                type="text"
                value={host}
                onChange={(e) => setHost(e.target.value)}
                placeholder="localhost"
              />
            </div>
            <div className="input-group">
              <label>ポート番号</label>
              <input
                type="number"
                value={port}
                onChange={(e) => setPort(Number(e.target.value))}
                placeholder="9056"
              />
            </div>
          </div>

          {/* Creo 起動制御 */}
          <div className="setting-card">
            <h3>
              <Zap size={16} />
              Creo CAD 起動制御
            </h3>
            <div className="input-group">
              <label>Creo 起動コマンド (バッチファイルのパス)</label>
              <input
                type="text"
                value={creoCommand}
                onChange={(e) => setCreoCommand(e.target.value)}
                placeholder="C:\ptc\...\parametric.bat"
              />
            </div>
            <button
              className="btn-secondary"
              onClick={startCreoCAD}
              disabled={isStartingCreo}
              style={{
                background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.15) 0%, rgba(6, 182, 212, 0.15) 100%)',
                borderColor: 'var(--primary)',
                color: 'var(--text-primary)',
                fontWeight: '600'
              }}
            >
              {isStartingCreo ? (
                <>
                  <Loader2 className="animate-spin" size={14} />
                  <span>Creo起動コマンド送信中...</span>
                </>
              ) : (
                <>
                  <Play size={14} className="text-primary" />
                  <span>Creo Parametric を起動</span>
                </>
              )}
            </button>
          </div>

          {/* テンプレートパス設定 */}
          <div className="setting-card">
            <h3>
              <FileCode size={16} />
              テンプレートファイル
            </h3>
            <div className="input-group">
              <label>アセンブリ用テンプレート (.asm)</label>
              <input
                type="text"
                value={templateAsm}
                onChange={(e) => setTemplateAsm(e.target.value)}
                placeholder="/absolute/path/to/template.asm"
              />
            </div>
            <div className="input-group">
              <label>パーツ用テンプレート (.prt)</label>
              <input
                type="text"
                value={templatePrt}
                onChange={(e) => setTemplatePrt(e.target.value)}
                placeholder="/absolute/path/to/template.prt"
              />
            </div>
          </div>

          {/* 材料ディレクトリ設定 */}
          <div className="setting-card">
            <h3>
              <FolderOpen size={16} />
              材料フォルダ
            </h3>
            <div className="input-group">
              <label>材料ファイル (.mtl) の配置パス</label>
              <input
                type="text"
                value={materialDir}
                onChange={(e) => setMaterialDir(e.target.value)}
                placeholder="/absolute/path/to/materials"
              />
            </div>
          </div>

          {/* パラメータマッピング設定（コピペ用テキストエリア形式） */}
          <div className="setting-card">
            <h3>
              <Layers size={16} />
              パラメータマッピング
            </h3>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>
              Excelのパラメータ名:Creoのパラメータ名 を改行区切りで入力してください（コピペ対応）
            </span>
            <textarea
              className="mapping-textarea"
              value={mappingText}
              onChange={(e) => setMappingText(e.target.value)}
              placeholder="Description_JA:DESCRIPTION&#10;Designer:DESIGNER&#10;Cost:COST"
            />
          </div>
        </div>

        <div className="sidebar-footer">
          <button className="btn-primary" onClick={() => setSidebarOpen(false)}>
            <CheckCircle size={16} />
            設定を保存して閉じる
          </button>
        </div>
      </aside>

      {/* メイン画面レイアウト */}
      <main className="main-workspace">
        
        {/* 左パネル: Excelアップローダー & ツリープレビュー */}
        <section className="workspace-panel glass">
          <div className="panel-header">
            <h2 className="panel-title">
              <FileSpreadsheet size={20} />
              Excel構成表プレビュー
            </h2>
          </div>

          <div className="panel-body">
            {/* アップローダー */}
            {!file ? (
              <div
                className={`uploader-box ${dragOver ? 'drag-over' : ''}`}
                onDragOver={handleDragOver}
                onDragLeave={handleDragLeave}
                onDrop={handleDrop}
                onClick={handleUploadBoxClick}
              >
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleFileSelect}
                  style={{ display: 'none' }}
                  accept=".xlsx, .xls"
                />
                <FileSpreadsheet className="uploader-icon" size={48} />
                <div className="uploader-text">
                  <h4>Excelファイルをドラッグ＆ドロップ</h4>
                  <p>または、ここをクリックしてファイルを選択</p>
                </div>
              </div>
            ) : (
              <div className="file-info animate-fade-in">
                <div className="file-info-left">
                  <FileSpreadsheet size={18} className="text-primary" />
                  <span>{file.name}</span>
                </div>
                <button
                  className="btn-remove-file"
                  onClick={clearFile}
                  disabled={isExecuting}
                  title="ファイルをクリア"
                >
                  <X size={16} />
                </button>
              </div>
            )}

            {/* ツリープレビュー表示 */}
            <div className="tree-container">
              {isLoading ? (
                <div className="empty-state">
                  <Loader2 className="animate-spin text-primary" size={32} />
                  <span>Excelを解析しています...</span>
                </div>
              ) : nodes.length === 0 ? (
                <div className="empty-state">
                  <Info size={32} />
                  <span>Excelファイルをアップロードすると、ここに自動解析されたCreoの構成ツリーが表示されます。</span>
                </div>
              ) : (
                <div className="tree-root">
                  {renderTreeNodes()}
                </div>
              )}
            </div>
          </div>
        </section>

        {/* 右パネル: 実行コントロール & ターミナルコンソール */}
        <section className="workspace-panel glass">
          <div className="panel-header">
            <h2 className="panel-title">
              <Cpu size={20} />
              Creo制御コンソール
            </h2>
            {/* 制御コンソール内の二重ステータス簡易表示 */}
            <div style={{ display: 'flex', gap: '0.4rem', fontSize: '0.7rem' }}>
              <span style={{ color: creosonConnected ? 'var(--accent-emerald)' : 'var(--accent-rose)' }}>
                ● Creoson
              </span>
              <span style={{ color: creoConnected ? 'var(--accent-emerald)' : 'var(--accent-rose)' }}>
                ● Creo
              </span>
            </div>
          </div>

          <div className="panel-body">
            {/* 実行ボタン */}
            <button
              className="btn-execute"
              onClick={executeGeneration}
              disabled={nodes.length === 0 || isExecuting || !creosonConnected}
            >
              {isExecuting ? (
                <>
                  <Loader2 className="animate-spin" size={18} />
                  <span>Creoモデル構築中...</span>
                </>
              ) : (
                <>
                  <Play size={18} />
                  <span>Creoツリー生成を実行</span>
                </>
              )}
            </button>

            {/* Creosonが切断されている場合の警告 */}
            {!creosonConnected && nodes.length > 0 && (
              <div className="animate-fade-in" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', background: 'rgba(244, 63, 94, 0.1)', border: '1px solid rgba(244, 63, 94, 0.3)', padding: '0.75rem', borderRadius: '8px', color: 'var(--accent-rose)', fontSize: '0.8rem' }}>
                <AlertTriangle size={16} style={{ flexShrink: 0 }} />
                <span>Creosonサーバーと接続されていません。ハンバーガーメニューからCreoを起動するか、接続先を確認してください。</span>
              </div>
            )}

            {/* プログレスバー */}
            {(isExecuting || execStatus !== 'idle') && (
              <div className="progress-container animate-fade-in">
                <div className="progress-info">
                  <span>進捗状況</span>
                  <span>{progress}%</span>
                </div>
                <div className="progress-bar-bg">
                  <div className="progress-bar-fill" style={{ width: `${progress}%` }} />
                </div>
              </div>
            )}

            {/* ターミナル風コンソール */}
            <div className="console-box">
              <div className="console-header">
                <div className="dot red" />
                <div className="dot yellow" />
                <div className="dot green" />
                <span className="console-title">creopyson-wrapper.log</span>
              </div>

              <div className="console-logs">
                {execLogs.length === 0 ? (
                  <div className="text-text-muted" style={{ fontStyle: 'italic', color: 'var(--text-muted)' }}>
                    待機中... 「Creoツリー生成を実行」またはサイドバーの「Creoを起動」を押すと実行ログが表示されます。
                  </div>
                ) : (
                  execLogs.map((log, index) => (
                    <div key={index} className={`log-entry ${log.type}`}>
                      [{log.time}] {log.message}
                    </div>
                  ))
                )}
                <div ref={consoleEndRef} />
              </div>
            </div>

            {/* 実行ステータス案内 */}
            {execStatus === 'success' && (
              <div className="animate-fade-in" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', background: 'rgba(16, 185, 129, 0.1)', border: '1px solid rgba(16, 185, 129, 0.3)', padding: '1rem', borderRadius: '8px', color: 'var(--accent-emerald)' }}>
                <CheckCircle size={20} style={{ flexShrink: 0 }} />
                <div>
                  <h4 style={{ margin: 0, fontSize: '0.9rem', fontWeight: 'bold' }}>ビルド成功</h4>
                  <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Creoモデルツリーが正常に構築され、パラメータと材料がロードされました！</p>
                </div>
              </div>
            )}

            {execStatus === 'error' && (
              <div className="animate-fade-in" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', background: 'rgba(244, 63, 94, 0.1)', border: '1px solid rgba(244, 63, 94, 0.3)', padding: '1rem', borderRadius: '8px', color: 'var(--accent-rose)' }}>
                <AlertTriangle size={20} style={{ flexShrink: 0 }} />
                <div>
                  <h4 style={{ margin: 0, fontSize: '0.9rem', fontWeight: 'bold' }}>エラーが発生しました</h4>
                  <p style={{ margin: 0, fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{errorMessage}</p>
                </div>
              </div>
            )}
          </div>
        </section>

      </main>
    </div>
  )
}

export default App
