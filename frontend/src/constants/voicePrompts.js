/**
 * Voice Prompts and Instructions for NeuroScan AI
 * Comprehensive voice assistance content
 */

export const VOICE_PROMPTS = {
  // Welcome and Navigation
  WELCOME: "Welcome to NeuroScan AI! I'm your intelligent voice assistant for Parkinson's disease detection. I can guide you through tests, explain results, and answer your questions. How can I help you today?",
  
  NAVIGATION_HELP: "You can navigate to three main tests: Voice Analysis for speech pattern detection, Drawing Analysis for hand tremor assessment, and Tablet Analysis for movement stability measurement. Would you like instructions for any specific test?",

  // Test Instructions
  VOICE_TEST_INTRO: "Let's begin the voice analysis test. This test analyzes your speech patterns to detect potential Parkinson's indicators. Speech changes are often early signs of the condition.",
  
  VOICE_TEST_INSTRUCTIONS: "Please ensure you're in a quiet environment with a good microphone. When you click record, first say 'Ahhhh' clearly for 3-5 seconds to test sustained phonation. Then read the provided sentence naturally. Speak at your normal pace and volume.",
  
  VOICE_TEST_RECORDING: "Great! I can see you're ready to record. Click the record button when you're comfortable, and remember: first 'Ahhhh' for 3-5 seconds, then read the sentence clearly.",

  DRAWING_TEST_INTRO: "Now for the drawing analysis test. This evaluates hand tremor and motor control by analyzing spiral drawings. Hand tremor is a common Parkinson's symptom that can be detected through drawing patterns.",
  
  DRAWING_TEST_INSTRUCTIONS: "You'll draw a spiral starting from the center and moving outward. Use your mouse, trackpad, or touchscreen. Try to keep the spiral smooth and continuous - don't worry about making it perfect. The AI analyzes smoothness, consistency, and tremor patterns in your drawing.",
  
  DRAWING_TEST_DRAWING: "Perfect! Now draw your spiral naturally. Start from the center dot and spiral outward. Take your time and draw as smoothly as you can.",

  TABLET_TEST_INTRO: "Time for the tablet analysis test. This test simulates accelerometer data to measure hand stability and detect micro-tremors that might indicate Parkinson's disease.",
  
  TABLET_TEST_INSTRUCTIONS: "This test measures your hand's stability and micro-movements. Simply click 'Start Analysis' and try to keep your hand as steady as possible for about 10 seconds. The system will simulate and analyze movement patterns similar to how a tablet would detect hand tremors.",
  
  TABLET_TEST_RUNNING: "Excellent! The analysis is running. Please keep your hand steady and relaxed. The system is measuring stability patterns that could indicate Parkinson's symptoms.",

  // Result Narrations
  RESULTS_INTRO: "Your NeuroScan AI analysis is complete! Let me walk you through your comprehensive results from all three detection methods.",
  
  RESULTS_DISCLAIMER: "Important reminder: NeuroScan AI is a screening tool designed to assist with early detection. These results are not a medical diagnosis. Always consult with a qualified neurologist or healthcare professional for proper medical evaluation and diagnosis.",

  // Help and Information
  PARKINSONS_INFO: "Parkinson's disease is a progressive neurological disorder affecting movement. It's characterized by tremors, muscle stiffness, slowness of movement, and balance problems. Early symptoms can be subtle, which is why screening tools like NeuroScan AI are valuable for early detection.",
  
  HOW_IT_WORKS: "NeuroScan AI uses advanced machine learning to analyze three key areas: Voice patterns detect speech changes common in Parkinson's, drawing analysis identifies hand tremor patterns, and tablet analysis measures movement stability. By combining these methods, we provide a comprehensive assessment.",
  
  ACCURACY_INFO: "Our system achieves strong accuracy across all methods: Voice analysis reaches 78.9% accuracy using acoustic feature analysis, drawing analysis achieves 73% accuracy with HOG feature detection, and tablet analysis shows 95% accuracy in movement pattern recognition. The multi-modal approach improves overall reliability.",
  
  NEXT_STEPS_POSITIVE: "If your results show positive indicators for Parkinson's symptoms, I recommend scheduling an appointment with a neurologist or movement disorder specialist. They can perform comprehensive clinical evaluations including DaTscan imaging, detailed movement assessments, and discuss treatment options if needed.",
  
  NEXT_STEPS_NEGATIVE: "If your results show low risk indicators, that's encouraging! However, if you're experiencing symptoms or have concerns, still consider consulting with a healthcare professional. Regular health monitoring is always beneficial, especially if you have a family history of Parkinson's.",

  // Error Handling
  ERROR_VOICE: "I encountered an issue with the voice analysis. Please ensure your microphone is working and you're in a quiet environment. Try refreshing the page and attempting the test again.",
  
  ERROR_DRAWING: "There was a problem with the drawing analysis. Please ensure your mouse or touch input is working properly. Try drawing the spiral again with smooth, continuous movements.",
  
  ERROR_TABLET: "The tablet analysis encountered an error. This might be due to browser compatibility issues. Try refreshing the page or using a different browser.",
  
  ERROR_CONNECTION: "I'm having trouble connecting to the analysis servers. Please check your internet connection and try again in a moment.",

  // Encouragement and Support
  ENCOURAGEMENT_START: "You're taking an important step in health monitoring. These tests are designed to be simple and stress-free. I'll guide you through each step.",
  
  ENCOURAGEMENT_PROGRESS: "You're doing great! Each test provides valuable data that helps our AI create a comprehensive assessment of your movement and speech patterns.",
  
  ENCOURAGEMENT_COMPLETE: "Excellent work completing all the tests! The AI is now analyzing your data using advanced machine learning algorithms trained on thousands of samples.",

  // Technical Explanations
  VOICE_TECH_EXPLAIN: "The voice analysis uses acoustic feature extraction to detect changes in speech patterns. It analyzes factors like vocal tremor, reduced loudness, and speech rhythm irregularities that can indicate Parkinson's disease.",
  
  DRAWING_TECH_EXPLAIN: "Drawing analysis uses computer vision and HOG (Histogram of Oriented Gradients) features to detect tremor patterns, spiral consistency, and motor control indicators in your hand movements.",
  
  TABLET_TECH_EXPLAIN: "Tablet analysis simulates accelerometer data to measure hand stability and detect micro-tremors. It analyzes movement frequency, amplitude, and consistency patterns associated with Parkinson's tremors.",

  // Privacy and Safety
  PRIVACY_INFO: "Your privacy is important to us. All test data is processed securely and can be deleted from our servers. Your personal health information is handled according to privacy regulations and best practices.",
  
  SAFETY_REMINDER: "Remember, this screening tool is designed to assist healthcare professionals, not replace them. If you have immediate health concerns or symptoms, please contact your doctor or healthcare provider directly."
};

// Dynamic result narration templates
export const generateResultNarration = (results) => {
  const { voice, drawing, tablet, overallRisk, confidence } = results;
  
  let narration = VOICE_PROMPTS.RESULTS_INTRO + " ";
  
  // Voice results
  if (voice) {
    const voiceRisk = voice.prediction === 1 ? "positive indicators" : "normal patterns";
    const voiceConf = (voice.confidence * 100).toFixed(1);
    narration += `Voice analysis detected ${voiceRisk} with ${voiceConf}% confidence. `;
    
    if (voice.prediction === 1) {
      narration += "This suggests some speech pattern changes that could be associated with Parkinson's disease. ";
    } else {
      narration += "Your speech patterns appear within normal ranges. ";
    }
  }
  
  // Drawing results
  if (drawing) {
    const drawingRisk = drawing.prediction === 1 ? "irregular movement patterns" : "normal spiral patterns";
    const drawingConf = (drawing.confidence * 100).toFixed(1);
    narration += `Drawing analysis found ${drawingRisk} with ${drawingConf}% confidence. `;
    
    if (drawing.prediction === 1) {
      narration += "Your spiral drawing shows some irregularities that might indicate hand tremor or motor control changes. ";
    } else {
      narration += "Your hand movements appear stable and controlled. ";
    }
  }
  
  // Tablet results
  if (tablet) {
    const tabletRisk = tablet.prediction === 1 ? "movement instability indicators" : "stable movement patterns";
    const tabletConf = (tablet.confidence * 100).toFixed(1);
    narration += `Tablet analysis detected ${tabletRisk} with ${tabletConf}% confidence. `;
    
    if (tablet.prediction === 1) {
      narration += "The movement stability test suggests some micro-tremors or stability issues. ";
    } else {
      narration += "Your hand stability measurements are within normal ranges. ";
    }
  }
  
  // Overall assessment
  const riskLevel = overallRisk.toLowerCase();
  const overallConf = (confidence * 100).toFixed(1);
  
  narration += `Your overall risk assessment is ${overallRisk} with ${overallConf}% system confidence. `;
  
  if (riskLevel.includes('high')) {
    narration += VOICE_PROMPTS.NEXT_STEPS_POSITIVE + " ";
  } else {
    narration += VOICE_PROMPTS.NEXT_STEPS_NEGATIVE + " ";
  }
  
  narration += VOICE_PROMPTS.RESULTS_DISCLAIMER;
  
  return narration;
};

// Common questions and answers for voice assistant
export const VOICE_QA = {
  "what is parkinson": VOICE_PROMPTS.PARKINSONS_INFO,
  "what is parkinsons": VOICE_PROMPTS.PARKINSONS_INFO,
  "parkinson disease": VOICE_PROMPTS.PARKINSONS_INFO,
  
  "how does this work": VOICE_PROMPTS.HOW_IT_WORKS,
  "how it works": VOICE_PROMPTS.HOW_IT_WORKS,
  "explain system": VOICE_PROMPTS.HOW_IT_WORKS,
  
  "accuracy": VOICE_PROMPTS.ACCURACY_INFO,
  "how accurate": VOICE_PROMPTS.ACCURACY_INFO,
  "reliability": VOICE_PROMPTS.ACCURACY_INFO,
  
  "next steps": VOICE_PROMPTS.NEXT_STEPS_POSITIVE,
  "what now": VOICE_PROMPTS.NEXT_STEPS_POSITIVE,
  "what should i do": VOICE_PROMPTS.NEXT_STEPS_POSITIVE,
  
  "privacy": VOICE_PROMPTS.PRIVACY_INFO,
  "data safety": VOICE_PROMPTS.PRIVACY_INFO,
  "security": VOICE_PROMPTS.PRIVACY_INFO,
  
  "voice test": VOICE_PROMPTS.VOICE_TECH_EXPLAIN,
  "drawing test": VOICE_PROMPTS.DRAWING_TECH_EXPLAIN,
  "tablet test": VOICE_PROMPTS.TABLET_TECH_EXPLAIN,
  
  "help": "I can provide test instructions, explain results, answer questions about Parkinson's disease, and guide you through the NeuroScan AI system. What would you like to know?",
  "instructions": "I can provide detailed instructions for any of the three tests: voice analysis, drawing analysis, or tablet analysis. Which test would you like instructions for?",
  
  "symptoms": "Common Parkinson's symptoms include tremors, muscle stiffness, slowness of movement, balance problems, and speech changes. However, symptoms vary between individuals and early signs can be subtle.",
  
  "treatment": "Parkinson's treatment typically involves medications, physical therapy, and sometimes surgical options like deep brain stimulation. Treatment plans are highly individualized and should always be discussed with a neurologist.",
  
  "early detection": "Early detection of Parkinson's can lead to better management and improved quality of life. Screening tools like NeuroScan AI help identify potential symptoms before they become severe, allowing for earlier medical intervention."
};