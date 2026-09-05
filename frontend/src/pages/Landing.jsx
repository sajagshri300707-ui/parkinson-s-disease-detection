import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ShieldCheck, Activity, BrainCircuit } from 'lucide-react';

export default function Landing() {
  const navigate = useNavigate();

  const handleStart = () => {
    navigate('/analyze');
  };

  return (
    <div className="min-h-screen bg-[#0a0a0a] text-slate-200 overflow-x-hidden">
      
      {/* ─── HERO SECTION ─── */}
      <section 
        className="relative w-full h-screen bg-cover bg-center bg-no-repeat flex flex-col items-center justify-center"
        style={{ backgroundImage: 'url(/hero_bg.jpg)' }}
      >
        {/* Subtle gradient overlay to ensure button stands out and blends bottom edge */}
        <div className="absolute inset-0 bg-gradient-to-b from-transparent via-transparent to-[#0a0a0a]"></div>

        <button 
          onClick={handleStart}
          className="relative z-10 px-10 py-4 rounded-full bg-black text-white font-semibold tracking-widest uppercase text-sm border border-slate-800 transition-all duration-300 hover:scale-105 hover:bg-slate-900 shadow-[0_0_40px_rgba(0,0,0,0.8)]"
        >
          Get Started
        </button>

        {/* Scroll indicator */}
        <div className="absolute bottom-8 left-1/2 -translate-x-1/2 z-10 animate-bounce opacity-50">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <line x1="12" y1="5" x2="12" y2="19"></line>
            <polyline points="19 12 12 19 5 12"></polyline>
          </svg>
        </div>
      </section>

      {/* ─── INFORMATION SECTION (PROFESSIONAL BLACK UI) ─── */}
      <section className="relative z-10 bg-[#0a0a0a] py-24 px-8 border-t border-slate-900">
        <div className="max-w-5xl mx-auto">
          
          <div className="text-center mb-20">
            <h2 className="text-3xl md:text-5xl font-bold tracking-tight mb-6 text-white font-display">
              Advanced Neuro-Acoustic Analysis
            </h2>
            <p className="text-slate-400 text-lg max-w-2xl mx-auto leading-relaxed">
              NeuroScan AI employs cutting-edge machine learning to extract and analyze clinical biomarkers from voice recordings and kinesthetic drawing tasks, offering research-grade diagnostic support.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            {/* Card 1 */}
            <div className="bg-[#111111] p-8 rounded-2xl border border-slate-800/60 hover:border-slate-700 transition-colors">
              <div className="w-12 h-12 rounded-full bg-slate-900 flex items-center justify-center mb-6 text-emerald-400">
                <Activity size={24} />
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">Vocal Biomarkers</h3>
              <p className="text-slate-400 text-sm leading-relaxed">
                Detects micro-tremors, phonation anomalies, and prosodic variations in sustained vowel sounds with extreme precision.
              </p>
            </div>

            {/* Card 2 */}
            <div className="bg-[#111111] p-8 rounded-2xl border border-slate-800/60 hover:border-slate-700 transition-colors">
              <div className="w-12 h-12 rounded-full bg-slate-900 flex items-center justify-center mb-6 text-purple-400">
                <BrainCircuit size={24} />
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">Kinesthetic Analysis</h3>
              <p className="text-slate-400 text-sm leading-relaxed">
                Evaluates Archimedean spiral and wave drawing dynamics using CNN feature extraction to identify motor impairment patterns.
              </p>
            </div>

            {/* Card 3 */}
            <div className="bg-[#111111] p-8 rounded-2xl border border-slate-800/60 hover:border-slate-700 transition-colors">
              <div className="w-12 h-12 rounded-full bg-slate-900 flex items-center justify-center mb-6 text-blue-400">
                <ShieldCheck size={24} />
              </div>
              <h3 className="text-xl font-semibold text-white mb-3">Research Grade</h3>
              <p className="text-slate-400 text-sm leading-relaxed">
                Built on validated datasets and fused multi-modal architectures to provide researchers with robust, non-invasive screening tools.
              </p>
            </div>
          </div>

        </div>
      </section>

    </div>
  );
}
