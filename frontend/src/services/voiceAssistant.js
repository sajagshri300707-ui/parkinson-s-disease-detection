/**
 * ElevenLabs Voice Assistant Service for NeuroScan AI
 * Uses @elevenlabs/client — the browser-native Conversational AI SDK
 */

import { Conversation } from '@elevenlabs/client';
import { VOICE_PROMPTS, generateResultNarration, VOICE_QA } from '../constants/voicePrompts';

class VoiceAssistantService {
  constructor() {
    this.agentId = import.meta.env.VITE_ELEVENLABS_AGENT_ID;
    this.conversation = null;
    this.isConnected = false;
    this.isPlaying = false;
    this.isSpeaking = false;
    this.statusCallback = null;

    if (!this.agentId) {
      console.warn('ElevenLabs Agent ID not found. Set VITE_ELEVENLABS_AGENT_ID in .env');
    }
  }

  /**
   * Start a live voice conversation with the ElevenLabs agent
   */
  async startConversation(onStatusChange) {
    if (this.conversation) return; // already running

    try {
      // Request microphone access
      await navigator.mediaDevices.getUserMedia({ audio: true });

      this.conversation = await Conversation.startSession({
        agentId: this.agentId,

        onConnect: () => {
          this.isConnected = true;
          console.log('✅ ElevenLabs agent connected');
          onStatusChange?.({ status: 'connected' });
        },

        onDisconnect: () => {
          this.isConnected = false;
          this.conversation = null;
          console.log('🔌 ElevenLabs agent disconnected');
          onStatusChange?.({ status: 'disconnected' });
        },

        onMessage: (message) => {
          console.log('📨 Agent message:', message);
        },

        onError: (error) => {
          console.error('❌ Agent error:', error);
          onStatusChange?.({ status: 'error', error });
        },

        onModeChange: (mode) => {
          // mode.mode is 'speaking' | 'listening'
          this.isSpeaking = mode.mode === 'speaking';
          onStatusChange?.({ status: mode.mode });
        },
      });

      return true;
    } catch (err) {
      console.error('Failed to start ElevenLabs conversation:', err);
      this.conversation = null;
      throw err;
    }
  }

  /**
   * End the live conversation session
   */
  async endConversation() {
    if (this.conversation) {
      await this.conversation.endSession();
      this.conversation = null;
      this.isConnected = false;
    }
  }

  /**
   * Check if mic permission is granted
   */
  async checkMicPermission() {
    try {
      const result = await navigator.permissions.query({ name: 'microphone' });
      return result.state; // 'granted' | 'denied' | 'prompt'
    } catch {
      return 'unknown';
    }
  }

  /**
   * Send a text message to the conversation (if supported by the agent)
   */
  sendTextMessage(text) {
    if (this.conversation) {
      this.conversation.sendUserMessage(text);
    }
  }

  /**
   * Get current connection status
   */
  getStatus() {
    return {
      isConnected: this.isConnected,
      isSpeaking: this.isSpeaking,
      hasSession: !!this.conversation,
      agentId: this.agentId,
    };
  }

  /**
   * Get voice instructions text for a given test type
   */
  getTestInstructions(testType) {
    switch (testType) {
      case 'voice':   return VOICE_PROMPTS.VOICE_TEST_INSTRUCTIONS;
      case 'drawing': return VOICE_PROMPTS.DRAWING_TEST_INSTRUCTIONS;
      case 'tablet':  return VOICE_PROMPTS.TABLET_TEST_INSTRUCTIONS;
      case 'report':  return VOICE_PROMPTS.RESULTS_INTRO;
      default:        return VOICE_PROMPTS.NAVIGATION_HELP;
    }
  }

  /**
   * Get narration text for results
   */
  getResultsNarration(results) {
    if (!results) return 'No results available yet. Please complete at least one test.';
    return generateResultNarration(results);
  }

  /**
   * Answer a question using the Q&A database
   */
  getAnswer(question) {
    const q = question.toLowerCase();
    for (const [key, answer] of Object.entries(VOICE_QA)) {
      if (q.includes(key)) return answer;
    }
    return VOICE_QA.help;
  }
}

// Singleton
const voiceAssistant = new VoiceAssistantService();
export default voiceAssistant;
