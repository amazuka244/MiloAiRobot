// MILO Camera Vision V1 settings. Change values here; no identity recognition is used.
export const CAMERA_CONFIG = {
  detectionIntervalMs: 450,
  presenceConfirmFrames: 3,
  absenceGraceMs: 8000,
  greetingCooldownMs: 5 * 60 * 1000,
  reentryCooldownMs: 60 * 1000,
  greetingStableMs: 1400,
  // Mixed mode: contextual greeting on presence + optional daily greeting window.
  scheduleEnabled: true,
  scheduleStart: '19:00',
  scheduleEnd: '19:30',
  // Model/runtime are downloaded from jsDelivr on first use; internet is required.
  mediapipeVersion: '0.10.14',
  modelUrl: 'https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite'
};
