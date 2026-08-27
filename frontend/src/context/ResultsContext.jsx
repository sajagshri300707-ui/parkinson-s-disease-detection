import { createContext, useContext, useState } from 'react'

const ResultsContext = createContext(null)

export function ResultsProvider({ children }) {
  const [voiceResult,   setVoiceResult]   = useState(null)
  const [spiralResult,  setSpiralResult]  = useState(null)
  const [waveResult,    setWaveResult]    = useState(null)
  const [tabletResult,  setTabletResult]  = useState(null)
  const [fusedResult,   setFusedResult]   = useState(null)

  return (
    <ResultsContext.Provider value={{
      voiceResult,  setVoiceResult,
      spiralResult, setSpiralResult,
      waveResult,   setWaveResult,
      tabletResult, setTabletResult,
      fusedResult,  setFusedResult,
    }}>
      {children}
    </ResultsContext.Provider>
  )
}

export const useResults = () => useContext(ResultsContext)
