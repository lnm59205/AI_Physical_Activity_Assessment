/**
 * STREAK.FIT - AI Biomechanics Assessment & Gamified Fitness Platform
 * High-Performance Client Application Controller
 * MediaPipe 33-point Pose Telemetry, Authentication Gateway, SQLite DB Sync & Settings Hub
 */

// Safe translation fallback
if (typeof window.t !== 'function') {
  window.t = function(key) {
    if (typeof TRANSLATIONS !== 'undefined') {
      const lang = localStorage.getItem('streakfit_lang') || 'vi';
      if (TRANSLATIONS[lang] && TRANSLATIONS[lang][key]) return TRANSLATIONS[lang][key];
      if (TRANSLATIONS['en'] && TRANSLATIONS['en'][key]) return TRANSLATIONS[lang][key];
    }
    return key;
  };
}

const isDemo = document.documentElement.hasAttribute('data-demo');

// ================= AUTH TOKEN FETCH INTERCEPTOR =================
(function initAuthFetch() {
  if (isDemo) return;
  const origFetch = window.fetch.bind(window);
  window.fetch = async function(input, init = {}) {
    const url = typeof input === 'string' ? input : (input && input.url) || '';
    const isApi = url.startsWith('/api/');
    const token = localStorage.getItem('streakfit_token');
    let nextInit = init;
    if (isApi && token) {
      const headers = new Headers(init.headers || (input instanceof Request ? input.headers : undefined));
      if (!headers.has('Authorization')) {
        headers.set('Authorization', `Bearer ${token}`);
      }
      nextInit = { ...init, headers };
    }
    const resp = await origFetch(input, nextInit);
    if (resp.status === 401 && isApi && !url.startsWith('/api/auth/')) {
      localStorage.removeItem('streakfit_token');
      localStorage.removeItem('streakfit_user');
      if (typeof currentUser !== 'undefined') currentUser = null;
      if (typeof showAuthGateway === 'function') showAuthGateway('signin');
    }
    return resp;
  };
})();

// ================= GLOBAL STATE =================
let currentUser = null;
let currentView = 'dashboard';
let currentExercise = 'squat';
let customUploadExercise = 'squat';
let selectedVideoFile = null;

let webcamStream = null;
let ws = null;
let isStreaming = false;
let streamInterval = null;
let workoutTimerInterval = null;
let workoutSeconds = 0;

let voiceEnabled = true;
let voiceLanguage = 'vi-VN';
let lastSpeechTime = 0;
let lastLiveCue = '';
let prevRepsCount = 0;
let wsSyncedRepsCount = 0;
let prevInvalidCount = 0;

let userState = null;
let activeCircuitStep = null;
let activeEvent = null;
let pendingVerifyEmail = '';
let resendTimerInterval = null;
let regSelectedFocus = 'strength';
let settingsSelectedFocus = 'strength';

let allRankTiers = [];
let heatmapYear = new Date().getFullYear();
let heatmapMonth = new Date().getMonth() + 1;

// MediaPipe 33 Landmark Skeleton Connections
const POSE_CONNECTIONS = [
  [0, 11], [0, 12],            // Head/neck to shoulders
  [11, 12], [11, 13], [13, 15], // Left arm
  [12, 14], [14, 16],          // Right arm
  [11, 23], [12, 24], [23, 24], // Torso
  [23, 25], [25, 27], [27, 29], [29, 31], [27, 31], // Left leg & foot
  [24, 26], [26, 28], [28, 30], [30, 32], [28, 32]  // Right leg & foot
];

// Athletic Biomechanics Keypoints (Includes head 0, major limbs, joints, and feet)
const ATHLETIC_JOINTS = new Set([0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32]);

// Vector SVG Image Icon, Custom Photo & Country Badge Helpers
function getAvatarHTML(val, imgClass = 'w-6 h-6 object-contain', fallbackText = 'M') {
  if (!val) return fallbackText;
  const clean = String(val).trim();

  // 1. Direct Image URL / Base64 Data URL (Uploaded custom photo)
  if (
    clean.startsWith('data:image/') ||
    clean.startsWith('http://') ||
    clean.startsWith('https://') ||
    clean.startsWith('/uploads/') ||
    clean.startsWith('/static/uploads/') ||
    clean.endsWith('.png') ||
    clean.endsWith('.jpg') ||
    clean.endsWith('.jpeg') ||
    clean.endsWith('.webp')
  ) {
    return `<img src="${clean}" class="w-full h-full object-cover rounded-full" alt="avatar" />`;
  }

  // 2. SVG Icon Presets
  const iconKey = clean.toLowerCase();
  const ICON_MAP = {
    'bolt': '/static/icons/bolt.svg',
    '⚡': '/static/icons/bolt.svg',
    'fire': '/static/icons/fire.svg',
    '🔥': '/static/icons/fire.svg',
    'trophy': '/static/icons/trophy.svg',
    '🏆': '/static/icons/trophy.svg',
    'target': '/static/icons/target.svg',
    '🎯': '/static/icons/target.svg',
    'star': '/static/icons/star.svg',
    '🌟': '/static/icons/star.svg',
    '⭐': '/static/icons/star.svg',
    'crown': '/static/icons/crown.svg',
    '👑': '/static/icons/crown.svg',
    'swords': '/static/icons/swords.svg',
    '⚔️': '/static/icons/swords.svg',
    'shield': '/static/icons/shield.svg',
    '🛡️': '/static/icons/shield.svg',
    'weightlifter': '/static/icons/weightlifter.svg',
    '🏋️': '/static/icons/weightlifter.svg',
    'bicep': '/static/icons/bicep.svg',
    '💪': '/static/icons/bicep.svg',
    'karate': '/static/icons/karate.svg',
    '🥋': '/static/icons/karate.svg',
    'ninja': '/static/icons/ninja.svg',
    '🥷': '/static/icons/ninja.svg',
    'lion': '/static/icons/lion.svg',
    '🦁': '/static/icons/lion.svg',
    'eagle': '/static/icons/eagle.svg',
    '🦅': '/static/icons/eagle.svg',
    'medal': '/static/icons/medal.svg',
    '🥇': '/static/icons/medal.svg',
    '🥈': '/static/icons/medal.svg',
    '🥉': '/static/icons/medal.svg',
    'rocket': '/static/icons/rocket.svg',
    '🚀': '/static/icons/rocket.svg',
    'brain': '/static/icons/ai-brain.svg',
    'ai-brain': '/static/icons/ai-brain.svg',
    '🤖': '/static/icons/ai-brain.svg',
    '🦾': '/static/icons/bicep.svg'
  };

  if (ICON_MAP[iconKey]) {
    return `<img src="${ICON_MAP[iconKey]}" class="${imgClass}" alt="${iconKey}"/>`;
  }
  if (clean.endsWith('.svg') || clean.startsWith('/static/icons/')) {
    const src = clean.startsWith('/') ? clean : `/static/icons/${clean}`;
    return `<img src="${src}" class="${imgClass}" alt="avatar"/>`;
  }
  return clean.length <= 4 ? clean.toUpperCase() : clean.substring(0, 2).toUpperCase();
}

function renderCountryBadge(countryStr) {
  if (!countryStr) return 'Toàn cầu';
  const c = String(countryStr).trim();
  if (c.includes('Việt Nam') || c.includes('VN') || c.includes('🇻🇳')) {
    return `<span class="inline-flex items-center gap-1"><img src="/static/icons/flag-vn.svg" class="w-4 h-3 inline-block object-contain" alt="VN"/><span>Việt Nam</span></span>`;
  }
  if (c.includes('Vương quốc Anh') || c.includes('Anh') || c.includes('GB') || c.includes('UK') || c.includes('🇬🇧')) {
    return `<span class="inline-flex items-center gap-1"><img src="/static/icons/flag-gb.svg" class="w-4 h-3 inline-block object-contain" alt="GB"/><span>Vương quốc Anh</span></span>`;
  }
  if (c.includes('Hoa Kỳ') || c.includes('Mỹ') || c.includes('US') || c.includes('USA') || c.includes('🇺🇸')) {
    return `<span class="inline-flex items-center gap-1"><img src="/static/icons/flag-gb.svg" class="w-4 h-3 inline-block object-contain" alt="US"/><span>Hoa Kỳ</span></span>`;
  }
  if (c.includes('Trung Quốc') || c.includes('CN') || c.includes('🇨🇳')) {
    return `<span class="inline-flex items-center gap-1"><img src="/static/icons/flag-cn.svg" class="w-4 h-3 inline-block object-contain" alt="CN"/><span>Trung Quốc</span></span>`;
  }
  if (c.includes('Nhật Bản') || c.includes('JP') || c.includes('🇯🇵')) {
    return `<span class="inline-flex items-center gap-1"><img src="/static/icons/flag-jp.svg" class="w-4 h-3 inline-block object-contain" alt="JP"/><span>Nhật Bản</span></span>`;
  }
  return c.replace(/[\U00010000-\U0010ffff\u2600-\u26ff\u2700-\u27bf]/g, '').trim() || 'Toàn cầu';
}

/* =========================================================================
 * 0. THEME & MULTI-LANGUAGE (i18n) & RANK ROADMAP CONTROLLER
 * ========================================================================= */

function initThemeMode() {
  const savedTheme = localStorage.getItem('streakfit_theme') || 'dark';
  applyThemeMode(savedTheme);
}

function toggleThemeMode() {
  const html = document.documentElement;
  const isDark = html.classList.contains('dark');
  const newMode = isDark ? 'light' : 'dark';
  applyThemeMode(newMode);
}

function applyThemeMode(mode) {
  const html = document.documentElement;
  localStorage.setItem('streakfit_theme', mode);
  
  if (mode === 'light') {
    html.classList.remove('dark');
    html.classList.add('light');
  } else {
    html.classList.remove('light');
    html.classList.add('dark');
  }

  const icons = document.querySelectorAll('#theme-toggle-icon, .theme-icon-shared');
  icons.forEach(ic => {
    ic.innerText = mode === 'light' ? 'dark_mode' : 'light_mode';
  });
}

function changeLanguage(lang) {
  if (typeof applyTranslations === 'function') {
    applyTranslations(lang);
  }
  updateLocalizedDynamicState();
}

function updateLocalizedDynamicState() {
  if (userState) {
    renderUserState(userState);
  }
}

async function fetchRankTiers() {
  try {
    const res = await fetch('/api/rank-tiers');
    if (!res.ok) return;
    const data = await res.json();
    if (data.success && data.tiers) {
      allRankTiers = data.tiers;
      if (userState) renderUserState(userState);
    }
  } catch (e) {
    console.warn("Could not load rank tiers:", e);
  }
}

function openRankTiersModal() {
  const modal = document.getElementById('modal-rank-tiers');
  if (modal) {
    modal.classList.remove('hidden');
    renderRankTiersModalContent();
  }
}

function closeRankTiersModal() {
  const modal = document.getElementById('modal-rank-tiers');
  if (modal) {
    modal.classList.add('hidden');
  }
}

function renderRankTiersModalContent() {
  const container = document.getElementById('rank-tiers-list-container');
  if (!container || !allRankTiers.length) return;

  const currentElo = (userState && userState.user) ? (userState.user.elo || 0) : (currentUser ? (currentUser.elo || 0) : 0);
  const userName = (userState && userState.user) ? userState.user.name : (currentUser ? currentUser.name : 'Athlete');
  const userTier = (userState && userState.user) ? userState.user.tier : 'Recruit Tier';

  // Update header summary inside modal
  const modalName = document.getElementById('modal-user-name');
  const modalPill = document.getElementById('modal-user-tier-pill');
  const modalElo = document.getElementById('modal-user-elo');
  const modalNextInfo = document.getElementById('modal-user-next-tier-info');
  
  if (modalName) modalName.innerText = userName;
  if (modalElo) modalElo.innerText = `${currentElo} ELO`;
  if (modalPill) {
    modalPill.innerText = userTier;
  }
  if (modalNextInfo && userState && userState.user) {
    modalNextInfo.innerText = `${userState.user.elo_needed} ELO to ${userState.user.next_tier}`;
  }

  const lang = (typeof currentLang !== 'undefined') ? currentLang : 'en';

  container.innerHTML = allRankTiers.map(tier => {
    const isCurrent = currentElo >= tier.min_elo && (tier.max_elo === 99999 || currentElo <= tier.max_elo);
    const isUnlocked = currentElo > tier.max_elo;
    const isLocked = currentElo < tier.min_elo;

    let localizedName = tier.name;
    let localizedCriteria = tier.criteria;
    if (lang === 'vi') {
      localizedName = tier.name_vi || tier.name;
      localizedCriteria = tier.criteria_vi || tier.criteria;
    } else if (lang === 'zh') {
      localizedName = tier.name_zh || tier.name;
      localizedCriteria = tier.criteria_zh || tier.criteria;
    } else if (lang === 'ja') {
      localizedName = tier.name_ja || tier.name;
      localizedCriteria = tier.criteria_ja || tier.criteria;
    }

    let statusBadge = '';
    if (isCurrent) {
      statusBadge = `<span class="px-2.5 py-1 rounded-full text-xs font-bold bg-primary-container text-on-primary shadow-[0_0_12px_rgba(183,245,43,0.4)] animate-pulse flex items-center gap-1">
        <span class="w-1.5 h-1.5 rounded-full bg-black animate-ping"></span> ${t('status_current')}
      </span>`;
    } else if (isUnlocked) {
      statusBadge = `<span class="px-2.5 py-1 rounded-full text-xs font-semibold bg-tertiary-container/20 text-tertiary-container flex items-center gap-1">
        <span class="material-symbols-outlined text-[14px]">check_circle</span> ${t('status_unlocked')}
      </span>`;
    } else {
      const needed = tier.min_elo - currentElo;
      statusBadge = `<span class="px-2.5 py-1 rounded-full text-xs font-semibold bg-surface-container-high text-on-surface-variant flex items-center gap-1">
        <span class="material-symbols-outlined text-[14px]">lock</span> ${needed} ELO
      </span>`;
    }

    const cardBorder = isCurrent 
      ? 'border-2 border-primary-container shadow-[0_0_20px_rgba(183,245,43,0.25)] bg-surface-container-high/60'
      : isUnlocked 
        ? 'border border-outline-variant/30 bg-surface-container/50 opacity-90'
        : 'border border-outline-variant/15 bg-surface-container-lowest/60 opacity-60';

    return `
      <div class="p-4 rounded-xl ${cardBorder} flex flex-col sm:flex-row sm:items-center justify-between gap-3 transition-all">
        <div class="flex items-center gap-3.5">
          <div class="w-12 h-12 rounded-xl flex items-center justify-center shrink-0 shadow-md" style="background-color: ${tier.badge_color}25; color: ${tier.badge_color}; border: 1px solid ${tier.badge_color}50;">
            <span class="material-symbols-outlined text-[26px]">${tier.icon}</span>
          </div>
          <div>
            <div class="flex items-center gap-2">
              <h4 class="font-label-lg font-bold text-on-surface text-base">${localizedName}</h4>
              <span class="font-label-sm text-xs px-2 py-0.5 rounded bg-surface-container-high text-on-surface-variant font-mono">
                ${tier.min_elo}${tier.max_elo === 99999 ? '+' : ' – ' + tier.max_elo} ELO
              </span>
            </div>
            <p class="font-body-sm text-on-surface-variant text-xs mt-0.5 max-w-lg leading-relaxed">${localizedCriteria}</p>
          </div>
        </div>
        <div class="flex items-center justify-end sm:justify-center shrink-0">
          ${statusBadge}
        </div>
      </div>
    `;
  }).join('');
}

/* =========================================================================
 * 1. AUTHENTICATION GATEKEEPER & CONTROLLER
 * ========================================================================= */

function applyUserRoleUI(role) {
  const isAdmin = Boolean(role === 'admin' || (currentUser && (currentUser.role === 'admin' || currentUser.is_admin)));
  const sidebarAthlete = document.getElementById('sidebar-athlete-wrap');
  const sidebarAdmin = document.getElementById('sidebar-admin-wrap');
  const headerAthlete = document.getElementById('header-status-athlete');
  const headerAdmin = document.getElementById('header-status-admin');
  const headerUserActions = document.getElementById('header-user-actions');
  const headerAdminActions = document.getElementById('header-admin-actions');

  if (isAdmin) {
    if (sidebarAthlete) {
      sidebarAthlete.classList.add('hidden');
      sidebarAthlete.classList.remove('flex');
    }
    if (sidebarAdmin) {
      sidebarAdmin.classList.remove('hidden');
      sidebarAdmin.classList.add('flex');
    }
    if (headerAthlete) headerAthlete.classList.add('hidden');
    if (headerAdmin) headerAdmin.classList.remove('hidden');
    if (headerUserActions) headerUserActions.classList.add('hidden');
    if (headerAdminActions) headerAdminActions.classList.remove('hidden');
  } else {
    if (sidebarAthlete) {
      sidebarAthlete.classList.remove('hidden');
      sidebarAthlete.classList.add('flex');
    }
    if (sidebarAdmin) {
      sidebarAdmin.classList.add('hidden');
      sidebarAdmin.classList.remove('flex');
    }
    if (headerAthlete) headerAthlete.classList.remove('hidden');
    if (headerAdmin) headerAdmin.classList.add('hidden');
    if (headerUserActions) headerUserActions.classList.remove('hidden');
    if (headerAdminActions) headerAdminActions.classList.add('hidden');
  }
}

function checkAuthGate() {
  // Streamlined build: bypass OTP/login gate and open directly to Webcam & Video Analysis
  hideAuthGateway();
  applyUserRoleUI('athlete');
  switchView('studio');
}

function showAuthGateway(mode = 'signin') {
  const authEl = document.getElementById('view-auth');
  if (authEl) {
    authEl.classList.remove('hidden');
  }
  showAuthMode(mode);
}

function hideAuthGateway() {
  const authEl = document.getElementById('view-auth');
  if (authEl) {
    authEl.classList.add('hidden');
  }
}

function showAuthMode(mode) {
  const panels = ['signin', 'register', 'verify', 'forgot'];
  panels.forEach(p => {
    const el = document.getElementById(`auth-panel-${p}`);
    if (el) {
      if (p === mode) el.classList.remove('hidden');
      else el.classList.add('hidden');
    }
  });

  if (mode === 'forgot') {
    document.getElementById('forgot-step-1').classList.remove('hidden');
    document.getElementById('forgot-step-2').classList.add('hidden');
  }
}

function togglePassVisibility(inputId, btnEl) {
  const input = document.getElementById(inputId);
  if (!input) return;
  if (input.type === 'password') {
    input.type = 'text';
    if (btnEl) btnEl.innerText = 'HIDE';
  } else {
    input.type = 'password';
    if (btnEl) btnEl.innerText = 'SHOW';
  }
}

function toggleLoginPassword() {
  const input = document.getElementById('login-password');
  const btn = document.getElementById('login-pass-toggle');
  if (!input) return;
  if (input.type === 'password') {
    input.type = 'text';
    if (btn) btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">visibility_off</span>';
  } else {
    input.type = 'password';
    if (btn) btn.innerHTML = '<span class="material-symbols-outlined text-[18px]">visibility</span>';
  }
}

function selectRegFocus(btnEl, focus) {
  regSelectedFocus = focus;
  document.querySelectorAll('.reg-focus-pill').forEach(btn => {
    btn.className = 'reg-focus-pill py-2 px-2 rounded-xl text-xs font-bold bg-[var(--panel-2)] text-[var(--muted)] flex items-center justify-center gap-1.5';
  });
  btnEl.className = 'reg-focus-pill py-2 px-2 rounded-xl text-xs font-bold bg-[var(--lime)] text-[#0c140e] shadow-sm flex items-center justify-center gap-1.5';
}

function quickFillAccount(type) {
  const emailInput = document.getElementById('login-email');
  const passInput = document.getElementById('login-password');
  if (type === 'demo') {
    if (emailInput) emailInput.value = 'demo';
    if (passInput) passInput.value = 'streakfit123';
  } else if (type === 'admin') {
    if (emailInput) emailInput.value = 'admin';
    if (passInput) passInput.value = 'streakfit123';
  }
  submitLogin();
}

function quickDemoLogin() {
  quickFillAccount('demo');
}

function quickLoginAdmin() {
  quickFillAccount('admin');
}

window.toggleLoginPassword = toggleLoginPassword;
window.quickDemoLogin = quickDemoLogin;
window.quickLoginAdmin = quickLoginAdmin;

// --- SUBMIT SIGN IN ---
async function submitLogin() {
  const email = document.getElementById('login-email').value.trim();
  const password = document.getElementById('login-password').value;

  if (!email || !password) {
    showNotificationToast("Vui lòng nhập tài khoản/email và mật khẩu.", "error");
    return;
  }

  try {
    const res = await fetch('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, password })
    });

    const data = await res.json();
    if (!res.ok || !data.success) {
      const err = data.error || "Đăng nhập thất bại.";
      showNotificationToast(err, "error");
      if (err.includes("not been verified") || err.includes("xác thực")) {
        pendingVerifyEmail = email;
        document.getElementById('verify-email-display').innerText = email;
        showAuthMode('verify');
      }
      return;
    }

    // Success
    currentUser = data.user;
    localStorage.setItem('streakfit_user', JSON.stringify(currentUser));
    if (data.token) localStorage.setItem('streakfit_token', data.token);
    hideAuthGateway();

    const isAdmin = Boolean(currentUser.role === 'admin' || currentUser.is_admin);
    applyUserRoleUI(currentUser.role);

    if (isAdmin) {
      showNotificationToast('Đăng nhập Quản Trị Viên thành công! Hệ thống sẵn sàng.', 'success');
      switchView('admin');
    } else {
      if (data.user_state) {
        renderUserState(data.user_state);
      } else {
        syncUserState();
      }
      showNotificationToast(`Xin chào ${currentUser.name}! Dữ liệu đã đồng bộ.`, 'success');
      switchView('dashboard');
      loadUserEvents();
    }

  } catch (err) {
    showNotificationToast("Lỗi kết nối khi đăng nhập: " + err.message, "error");
  }
}

// --- SUBMIT REGISTRATION ---
async function submitRegister() {
  const name = document.getElementById('reg-name').value.trim();
  const email = document.getElementById('reg-email').value.trim();
  const password = document.getElementById('reg-password').value;
  const confPassword = document.getElementById('reg-conf-password').value;

  if (!name || !email || !password) {
    showNotificationToast("Please fill in all registration fields.", "error");
    return;
  }

  if (password !== confPassword) {
    showNotificationToast("Passkeys do not match.", "error");
    return;
  }

  if (password.length < 6) {
    showNotificationToast("Passkey must be at least 6 characters.", "error");
    return;
  }

  try {
    const res = await fetch('/api/auth/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name, email, password, focus: regSelectedFocus })
    });

    const data = await res.json();
    if (!res.ok || !data.success) {
      showNotificationToast(data.error || "Registration failed.", "error");
      return;
    }

    pendingVerifyEmail = email;
    document.getElementById('verify-email-display').innerText = email;
    showAuthMode('verify');

    // Notify user of code
    if (data.real_email_sent) {
      showNotificationToast(`Real email sent to ${email}! Please check your inbox or spam.`, 'success');
    } else {
      const otpMsg = data.simulated_otp 
        ? `Real email not sent (SMTP not configured yet). Code: [ ${data.simulated_otp} ]` 
        : `Verification code dispatched to ${email}!`;
      showNotificationToast(otpMsg, 'info');
    }

    startResendCountdown();

  } catch (err) {
    showNotificationToast("Registration error: " + err.message, "error");
  }
}

// --- SUBMIT EMAIL OTP VERIFICATION ---
async function submitVerifyOtp() {
  const code = document.getElementById('verify-otp-input').value.trim();
  if (!code || code.length !== 6) {
    showNotificationToast("Please enter the 6-digit verification code.", "error");
    return;
  }

  try {
    const res = await fetch('/api/auth/verify-email', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: pendingVerifyEmail, code })
    });

    const data = await res.json();
    if (!res.ok || !data.success) {
      showNotificationToast(data.error || "Invalid or expired code.", "error");
      return;
    }

    currentUser = data.user;
    localStorage.setItem('streakfit_user', JSON.stringify(currentUser));
    if (data.token) localStorage.setItem('streakfit_token', data.token);
    hideAuthGateway();

    if (data.user_state) {
      renderUserState(data.user_state);
    } else {
      syncUserState();
    }

    showNotificationToast(`Account verified! Welcome to STREAK.FIT, ${currentUser.name}!`, 'success');
    switchView('dashboard');

  } catch (err) {
    showNotificationToast("Verification error: " + err.message, "error");
  }
}

function startResendCountdown() {
  let seconds = 60;
  const btn = document.getElementById('btn-resend-otp');
  btn.disabled = true;
  btn.innerText = `Resend in ${seconds}s`;

  if (resendTimerInterval) clearInterval(resendTimerInterval);
  resendTimerInterval = setInterval(() => {
    seconds--;
    if (seconds <= 0) {
      clearInterval(resendTimerInterval);
      btn.disabled = false;
      btn.innerText = 'Resend Code';
    } else {
      btn.innerText = `Resend in ${seconds}s`;
    }
  }, 1000);
}

async function resendRegistrationOtp() {
  if (!pendingVerifyEmail) return;
  try {
    const res = await fetch('/api/auth/resend-otp', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: pendingVerifyEmail, action: 'register' })
    });
    const data = await res.json();
    if (data.real_email_sent) {
      showNotificationToast(`New real verification email dispatched to ${pendingVerifyEmail}! Check your inbox.`, 'success');
    } else if (data.simulated_otp) {
      showNotificationToast(`Real email not sent (SMTP not setup). New Code: [ ${data.simulated_otp} ]`, 'info');
    } else {
      showNotificationToast(`New code dispatched to ${pendingVerifyEmail}`, 'success');
    }
    startResendCountdown();
  } catch (err) {
    showNotificationToast("Resend failed: " + err.message, "error");
  }
}

// --- FORGOT PASSWORD RECOVERY ---
async function submitForgotRequest() {
  const email = document.getElementById('forgot-email').value.trim();
  if (!email) {
    showNotificationToast("Please enter your email.", "error");
    return;
  }

  try {
    const res = await fetch('/api/auth/forgot-password-request', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email })
    });
    const data = await res.json();
    if (!res.ok || !data.success) {
      showNotificationToast(data.error || "Email not found.", "error");
      return;
    }

    document.getElementById('forgot-step-1').classList.add('hidden');
    document.getElementById('forgot-step-2').classList.remove('hidden');

    if (data.real_email_sent) {
      showNotificationToast(`Real recovery email dispatched to ${email}! Check your inbox.`, 'success');
    } else {
      const otpMsg = data.simulated_otp 
        ? `Real email not sent (SMTP not setup). Reset Code: [ ${data.simulated_otp} ]` 
        : `Reset code dispatched to ${email}`;
      showNotificationToast(otpMsg, 'info');
    }

  } catch (err) {
    showNotificationToast("Request failed: " + err.message, "error");
  }
}

async function submitForgotReset() {
  const email = document.getElementById('forgot-email').value.trim();
  const code = document.getElementById('forgot-otp-input').value.trim();
  const newPass = document.getElementById('forgot-new-pass').value;
  const confPass = document.getElementById('forgot-conf-pass').value;

  if (!code || !newPass) {
    showNotificationToast("Please enter the recovery code and new passkey.", "error");
    return;
  }
  if (newPass !== confPass) {
    showNotificationToast("Passkeys do not match.", "error");
    return;
  }

  try {
    const res = await fetch('/api/auth/forgot-password-verify', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email, code, new_password: newPass })
    });
    const data = await res.json();
    if (!res.ok || !data.success) {
      showNotificationToast(data.error || "Invalid or expired recovery code.", "error");
      return;
    }

    showNotificationToast("Passkey updated successfully! Please sign in.", "success");
    showAuthMode('signin');

  } catch (err) {
    showNotificationToast("Reset error: " + err.message, "error");
  }
}

function resendVerificationOtp() {
  return resendRegistrationOtp();
}

function submitForgotPassword() {
  return submitForgotRequest();
}

function submitResetPasswordWithOtp() {
  return submitForgotReset();
}

window.resendVerificationOtp = resendVerificationOtp;
window.submitForgotPassword = submitForgotPassword;
window.submitResetPasswordWithOtp = submitResetPasswordWithOtp;

function logoutUser() {
  if (webcamStream) {
    toggleStudioWebcam();
  }
  localStorage.removeItem('streakfit_user');
  localStorage.removeItem('streakfit_token');
  currentUser = null;
  applyUserRoleUI('athlete');
  showNotificationToast("Đã đăng xuất khỏi STREAK.FIT.", "info");
  showAuthGateway('signin');
}

/* =========================================================================
 * 2. SPA VIEW NAVIGATION & ROLE RESTRICTION
 * ========================================================================= */

function switchView(viewName) {
  if (isDemo && !['studio', 'benchmarks'].includes(viewName)) return;
  if (!isDemo && !currentUser && viewName !== 'auth') {
    showAuthGateway('signin');
    return;
  }

  const isAdmin = Boolean(currentUser && (currentUser.role === 'admin' || currentUser.is_admin));
  if (isAdmin) {
    // Admin is strictly confined to admin view only
    viewName = 'admin';
  } else {
    // Athletes and Demo are completely barred from admin view
    if (viewName === 'admin') {
      viewName = 'dashboard';
    }
  }

  if (isDemo && viewName === 'benchmarks' && (window.streakFitEngine?.isStreaming || window.streakFitEngine?.starting)) {
    window.streakFitEngine.stop();
  }
  if (viewName === "studio" && currentView === "benchmarks") invalidateUpload();
  currentView = viewName;

  // Toggle view sections inside main
  const views = ['dashboard', 'studio', 'benchmarks', 'ghost', 'leaderboard', 'settings', 'admin'];
  views.forEach(v => {
    const el = document.getElementById(`view-${v}`);
    if (el) {
      if (v === viewName) {
        el.classList.remove('hidden');
      } else {
        el.classList.add('hidden');
      }
    }
  });

  if (isDemo) {
    document.querySelectorAll('[data-demo-view]').forEach(button => {
      if (button.dataset.demoView === viewName) button.setAttribute('aria-current', 'page');
      else button.removeAttribute('aria-current');
    });
  } else if (!isAdmin) {
    // Update Athlete Sidebar Nav Styling
    const navIds = ['nav-dashboard', 'nav-studio', 'nav-benchmarks', 'nav-ghost', 'nav-leaderboard', 'nav-settings'];
    navIds.forEach(id => {
      const navEl = document.getElementById(id);
      if (!navEl) return;

      const isActive = id === `nav-${viewName}`;
      if (isActive) {
        navEl.className = 'nav-btn active cursor-pointer';
      } else {
        navEl.className = 'nav-btn cursor-pointer';
      }
    });

    if (viewName === 'benchmarks') {
      loadBenchmarkSamples();
    } else if (viewName === 'settings') {
      loadSettingsFields();
    } else if (viewName === 'leaderboard') {
      renderRankTiersRoadmap();
    } else if (viewName === 'ghost') {
      loadGhostArenaData();
    } else if (viewName === 'dashboard') {
      fetchAndRenderMonthlyHeatmap(heatmapYear, heatmapMonth);
      loadUserEvents();
    }
  } else {
    // Admin portal initialized
    loadAdminDashboard();
  }

  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function adminScrollTo(section) {
  const el = document.getElementById(`admin-section-${section}`);
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  // Update admin nav active pill styles
  ['telemetry', 'users', 'events'].forEach(sec => {
    const nav = document.getElementById(`nav-admin-${sec}`);
    if (nav) {
      if (sec === section) {
        nav.className = 'flex items-center gap-space-sm px-space-md py-space-sm rounded-lg font-label-lg text-label-lg transition-all bg-surface-container-high text-primary-container font-bold shadow-sm';
      } else {
        nav.className = 'flex items-center gap-space-sm px-space-md py-space-sm rounded-lg font-label-lg text-label-lg text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface transition-all';
      }
    }
  });
}

function scrollToGhost() {
  switchView('ghost');
}

function scrollToLeaderboard() {
  switchView('leaderboard');
}

/* =========================================================================
 * ADMIN DASHBOARD & REALTIME USER DIRECTORY / EVENTS MANAGEMENT
 * ========================================================================= */

let allAdminUsers = [];
let adminSearchQuery = '';
let adminCurrentFilter = 'all';

async function loadAdminDashboard() {
  if (!currentUser) return;
  const userId = currentUser.id;
  const userEmail = currentUser.email || '';

  // 1. Fetch System Telemetry & User Directory
  try {
    const res = await fetch(`/api/admin/system-stats?user_id=${userId}&email=${encodeURIComponent(userEmail)}`);
    const data = await res.json();
    if (data.success && data.stats) {
      const stats = data.stats;
      allAdminUsers = stats.users || [];

      // Calculate Active Users (users verified or having active streaks/workouts)
      const activeUsersList = allAdminUsers.filter(u => u.is_verified === 1 || (u.streak_days && u.streak_days > 0) || (u.total_reps && u.total_reps > 0));
      const activeCount = activeUsersList.length;

      const usersEl = document.getElementById('admin-stat-users');
      const activeUsersEl = document.getElementById('admin-stat-active-users');
      const workoutsEl = document.getElementById('admin-stat-workouts');
      const repsEl = document.getElementById('admin-stat-reps');
      const formEl = document.getElementById('admin-stat-form');
      const activeEventsEl = document.getElementById('admin-stat-active-events');
      const headerActiveBadge = document.getElementById('header-admin-active-badge');

      if (usersEl) usersEl.innerText = Number(stats.total_users || allAdminUsers.length).toLocaleString();
      if (activeUsersEl) activeUsersEl.innerText = `${activeCount} / ${allAdminUsers.length}`;
      if (workoutsEl) workoutsEl.innerText = Number(stats.total_workouts || 0).toLocaleString();
      if (repsEl) repsEl.innerText = Number(stats.total_reps || 0).toLocaleString();
      if (formEl) formEl.innerText = `${stats.avg_form_score || 0}%`;
      if (activeEventsEl) activeEventsEl.innerText = Number(stats.active_events_count || 0).toLocaleString();
      if (headerActiveBadge) headerActiveBadge.innerText = `${activeCount} Người dùng hoạt động`;

      // Update filter counts
      const countAll = document.getElementById('count-filter-all');
      const countActive = document.getElementById('count-filter-active');
      const countAthlete = document.getElementById('count-filter-athlete');
      const countAdmin = document.getElementById('count-filter-admin');

      if (countAll) countAll.innerText = allAdminUsers.length;
      if (countActive) countActive.innerText = activeCount;
      if (countAthlete) countAthlete.innerText = allAdminUsers.filter(u => u.role !== 'admin' && !u.is_admin).length;
      if (countAdmin) countAdmin.innerText = allAdminUsers.filter(u => u.role === 'admin' || u.is_admin).length;

      filterAndRenderAdminUsers();
    }
  } catch (err) {
    console.error("Failed to load admin system stats:", err);
  }

  // 2. Fetch Events
  try {
    const res = await fetch(`/api/admin/events?user_id=${userId}&email=${encodeURIComponent(userEmail)}`);
    const data = await res.json();
    if (data.success && data.events) {
      renderAdminEventsTable(data.events);
    }
  } catch (err) {
    console.error("Failed to load admin events:", err);
  }
}

function handleAdminUserSearch(query) {
  adminSearchQuery = (query || '').trim().toLowerCase();
  filterAndRenderAdminUsers();
}

function setAdminUserFilter(filterType, btnEl) {
  adminCurrentFilter = filterType;
  document.querySelectorAll('.admin-user-filter-pill').forEach(pill => {
    pill.className = 'admin-user-filter-pill px-3 py-1.5 rounded-lg bg-surface-container-high hover:bg-surface-bright text-on-surface font-label-sm text-xs font-semibold cursor-pointer transition-all';
  });
  if (btnEl) {
    btnEl.className = 'admin-user-filter-pill px-3 py-1.5 rounded-lg bg-primary-container text-on-primary font-label-sm text-xs font-bold cursor-pointer transition-all shadow-sm';
  }
  filterAndRenderAdminUsers();
}

function resetAdminUserFilters() {
  adminSearchQuery = '';
  adminCurrentFilter = 'all';
  const searchInput = document.getElementById('admin-user-search-input');
  if (searchInput) searchInput.value = '';
  const allBtn = document.getElementById('admin-filter-pill-all');
  if (allBtn) setAdminUserFilter('all', allBtn);
  else filterAndRenderAdminUsers();
}

function filterAndRenderAdminUsers() {
  const tbody = document.getElementById('admin-users-tbody');
  const countEl = document.getElementById('admin-users-count');
  if (!tbody) return;

  let filtered = allAdminUsers;

  // Filter by role / status
  if (adminCurrentFilter === 'active') {
    filtered = filtered.filter(u => u.is_verified === 1 || (u.streak_days && u.streak_days > 0) || (u.total_reps && u.total_reps > 0));
  } else if (adminCurrentFilter === 'athlete') {
    filtered = filtered.filter(u => u.role !== 'admin' && !u.is_admin);
  } else if (adminCurrentFilter === 'admin') {
    filtered = filtered.filter(u => u.role === 'admin' || u.is_admin);
  }

  // Filter by search query
  if (adminSearchQuery) {
    filtered = filtered.filter(u => {
      const name = (u.name || '').toLowerCase();
      const email = (u.email || '').toLowerCase();
      const id = String(u.id || '');
      const tier = (u.tier || '').toLowerCase();
      const elo = String(u.elo || '');
      return name.includes(adminSearchQuery) || 
             email.includes(adminSearchQuery) || 
             id.includes(adminSearchQuery) || 
             tier.includes(adminSearchQuery) || 
             elo.includes(adminSearchQuery);
    });
  }

  if (countEl) countEl.innerText = `Đang hiển thị ${filtered.length} / ${allAdminUsers.length} tài khoản`;

  if (!filtered.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="py-8 text-center text-on-surface-variant font-body-sm italic">Không tìm thấy người dùng nào phù hợp với điều kiện tìm kiếm.</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map(u => {
    const isUserAdmin = Boolean(u.role === 'admin' || u.is_admin);
    const roleBadge = isUserAdmin
      ? `<span class="px-2.5 py-0.5 rounded-full bg-error/20 text-error font-bold text-[11px] border border-error/30 inline-flex items-center gap-1"><span class="w-1.5 h-1.5 rounded-full bg-error"></span>ADMIN</span>`
      : `<span class="px-2.5 py-0.5 rounded-full bg-primary-container/20 text-primary-container font-semibold text-[11px] border border-primary-container/30 inline-flex items-center gap-1"><span class="w-1.5 h-1.5 rounded-full bg-primary-container"></span>VẬN ĐỘNG VIÊN</span>`;

    const isActive = Boolean(u.is_verified === 1 || (u.streak_days && u.streak_days > 0) || (u.total_reps && u.total_reps > 0));
    const activeStatusBadge = isActive
      ? `<span class="px-2.5 py-0.5 rounded-full bg-tertiary-container/20 text-tertiary-container font-semibold text-xs flex items-center gap-1 w-max"><span class="w-1.5 h-1.5 rounded-full bg-tertiary-container animate-pulse"></span> Đang Hoạt Động</span>`
      : `<span class="px-2.5 py-0.5 rounded-full bg-surface-container-high text-on-surface-variant text-xs flex items-center gap-1 w-max"><span class="w-1.5 h-1.5 rounded-full bg-outline"></span> Chưa Kích Hoạt</span>`;

    const userInitial = (u.name && u.name.length > 0) ? u.name.substring(0, 2).toUpperCase() : 'AT';

    return `
      <tr class="hover:bg-surface-container transition-colors">
        <td class="py-3 px-3">
          <div class="flex items-center gap-2.5">
            <div class="w-8 h-8 rounded-full bg-surface-container-high border border-outline-variant/30 flex items-center justify-center font-bold text-xs text-primary-container shrink-0 overflow-hidden">
              ${getAvatarHTML(u.avatar || u.name, 'w-5 h-5 object-contain', userInitial)}
            </div>
            <div>
              <div class="font-bold text-on-surface text-sm flex items-center gap-1.5">
                <span>${u.name || 'Người dùng'}</span>
                <span class="text-[10px] text-on-surface-variant font-mono">#ID-${u.id}</span>
              </div>
              <div class="text-[11px] text-on-surface-variant font-mono mt-0.5">${u.email}</div>
            </div>
          </div>
        </td>
        <td class="py-3 px-3">
          ${roleBadge}
        </td>
        <td class="py-3 px-3">
          ${activeStatusBadge}
        </td>
        <td class="py-3 px-3">
          <div class="font-bold text-on-surface font-mono text-sm">${(u.elo || 0).toLocaleString()} ELO</div>
          <span class="text-[11px] text-primary-container font-medium block">${u.tier || 'Recruit Tier'}</span>
        </td>
        <td class="py-3 px-3 font-semibold text-error font-mono text-xs">
          <span class="inline-flex items-center gap-1"><img src="/static/icons/fire.svg" class="w-3.5 h-3.5" alt="streak" /> ${u.streak_days || 0} ngày</span>
        </td>
        <td class="py-3 px-3 font-mono font-bold text-tertiary-container text-xs">
          <span class="inline-flex items-center gap-1"><img src="/static/icons/bolt.svg" class="w-3.5 h-3.5" alt="reps" /> ${(u.total_reps || 0).toLocaleString()} reps</span>
        </td>
        <td class="py-3 px-3 text-right">
          <button onclick="openAdminUserProfile(${u.id})" class="px-3 py-1.5 rounded-lg bg-surface-container-high hover:bg-primary-container hover:text-on-primary text-on-surface font-label-sm text-xs font-semibold transition-all inline-flex items-center gap-1.5 cursor-pointer shadow-sm" title="Xem chi tiết hồ sơ cá nhân của người này">
            <span class="material-symbols-outlined text-[16px]">visibility</span>
            <span>Xem Hồ Sơ</span>
          </button>
        </td>
      </tr>
    `;
  }).join('');
}

function openAdminUserProfile(userId) {
  const u = allAdminUsers.find(user => user.id === userId);
  if (!u) return;

  let tierObj = (typeof allRankTiers !== 'undefined' && allRankTiers.length) 
    ? allRankTiers.find(t => t.name === u.tier || t.id === u.tier_id) 
    : null;

  const userModel = {
    ...u,
    is_user: false,
    avatar: u.avatar || ((u.name && u.name.length > 0) ? u.name.substring(0, 2).toUpperCase() : 'AT'),
    country: u.country || 'Việt Nam',
    reps: u.total_reps || u.daily_completed || 0,
    streak: u.streak_days || 0,
    best_streak: u.streak_days || 0,
    tier_color: tierObj ? tierObj.badge_color : '#0284c7',
    tier_icon: tierObj ? tierObj.icon : 'shield_person',
    tier_name: u.tier || 'Recruit Tier',
    tier_name_vi: tierObj ? (tierObj.name_vi || u.tier) : (u.tier || 'Tân Binh'),
    tier_min_elo: u.tier_min_elo || 0,
    tier_next_elo: u.tier_next_elo || 300,
    elo_needed: u.elo_needed !== undefined ? u.elo_needed : 0
  };

  renderProfileModalContent(userModel, false);
  const modal = document.getElementById('modal-athlete-profile');
  if (modal) modal.classList.remove('hidden');
}

async function submitCreateEvent() {
  if (!currentUser) return;
  const title = document.getElementById('admin-event-title').value.trim();
  const exercise = document.getElementById('admin-event-exercise').value;
  const reps = parseInt(document.getElementById('admin-event-reps').value) || 100;
  const elo = parseInt(document.getElementById('admin-event-elo').value) || 250;
  const xp = parseInt(document.getElementById('admin-event-xp').value) || 500;
  const endDate = document.getElementById('admin-event-end-date').value;
  const desc = document.getElementById('admin-event-desc').value.trim();

  if (!title || !desc) {
    showNotificationToast("Vui lòng điền đầy đủ tên và mô tả sự kiện.", "error");
    return;
  }

  try {
    const res = await fetch('/api/admin/events', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: currentUser.id,
        email: currentUser.email,
        title: title,
        description: desc,
        exercise: exercise,
        target_reps: reps,
        reward_elo: elo,
        reward_xp: xp,
        end_date: endDate
      })
    });

    const data = await res.json();
    if (!res.ok || !data.success) {
      showNotificationToast(data.error || "Không thể tạo sự kiện.", "error");
      return;
    }

    showNotificationToast("Sự kiện mới đã được phát động tới toàn bộ người dùng!", "success");
    document.getElementById('admin-event-title').value = '';
    document.getElementById('admin-event-desc').value = '';
    if (data.events) {
      renderAdminEventsTable(data.events);
    } else {
      loadAdminDashboard();
    }
  } catch (err) {
    showNotificationToast("Lỗi mạng khi tạo sự kiện: " + err.message, "error");
  }
}

async function toggleEventActive(eventId) {
  if (!currentUser) return;
  try {
    const res = await fetch(`/api/admin/events/${eventId}/toggle`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: currentUser.id, email: currentUser.email })
    });
    const data = await res.json();
    if (data.success && data.events) {
      renderAdminEventsTable(data.events);
      showNotificationToast("Đã thay đổi trạng thái sự kiện thành công.", "success");
    }
  } catch (err) {
    showNotificationToast("Lỗi khi chuyển trạng thái: " + err.message, "error");
  }
}

async function deleteEvent(eventId) {
  if (!currentUser) return;
  if (!confirm("Bạn có chắc chắn muốn xóa sự kiện này khỏi hệ thống?")) return;

  try {
    const res = await fetch(`/api/admin/events/${eventId}?user_id=${currentUser.id}&email=${encodeURIComponent(currentUser.email)}`, {
      method: 'DELETE'
    });
    const data = await res.json();
    if (data.success && data.events) {
      renderAdminEventsTable(data.events);
      showNotificationToast("Đã xóa sự kiện thành công.", "success");
    }
  } catch (err) {
    showNotificationToast("Lỗi khi xóa sự kiện: " + err.message, "error");
  }
}

function renderAdminEventsTable(events) {
  const tbody = document.getElementById('admin-events-tbody');
  const countEl = document.getElementById('admin-events-count');
  if (countEl) countEl.innerText = events ? events.length : 0;
  if (!tbody) return;

  if (!events || !events.length) {
    tbody.innerHTML = `<tr><td colspan="7" class="py-8 text-center text-[var(--muted)] text-xs italic">Chưa có sự kiện nào được tạo.</td></tr>`;
    return;
  }

  tbody.innerHTML = events.map(ev => {
    const isActive = Boolean(ev.is_active);
    const exLabel = ev.exercise === 'pushup' ? 'Hít Đất Chuẩn' : 'Squat Kỹ Thuật';
    const statusBadge = isActive
      ? `<span class="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-lime-400/20 text-lime-400 border border-lime-400/30">ĐANG MỞ</span>`
      : `<span class="px-2 py-0.5 rounded-full text-[10px] font-mono font-bold bg-[var(--panel-2)] text-[var(--muted)] border border-[var(--line)]">TẠM DỪNG</span>`;

    return `
      <tr class="hover:bg-[var(--panel-2)]/60 transition-colors">
        <td class="py-3 px-3">
          <strong class="text-xs font-bold text-[var(--ink)] block">${ev.title}</strong>
          <span class="text-[11px] text-[var(--muted)] line-clamp-1">${ev.description || ''}</span>
        </td>
        <td class="py-3 px-3 font-mono text-xs">${exLabel}</td>
        <td class="py-3 px-3 font-mono text-xs font-bold">${ev.target_reps || 50} reps</td>
        <td class="py-3 px-3 font-mono text-xs text-[var(--lime)] font-bold">+${ev.reward_elo || 50} ELO / +${ev.reward_xp || 500} XP</td>
        <td class="py-3 px-3">${statusBadge}</td>
        <td class="py-3 px-3 font-mono text-xs text-[var(--muted)]">${ev.end_date || 'Không thời hạn'}</td>
        <td class="py-3 px-3 text-right">
          <div class="inline-flex items-center gap-1.5">
            <button type="button" onclick="toggleEventActive(${ev.id})" class="btn text-[11px] py-1 px-2.5">${isActive ? 'Tạm dừng' : 'Kích hoạt'}</button>
            <button type="button" onclick="deleteEvent(${ev.id})" class="btn text-[11px] py-1 px-2.5 text-[var(--orange)]">Xóa</button>
          </div>
        </td>
      </tr>
    `;
  }).join('');
}

/* =========================================================================
 * ATHLETE DASHBOARD: ACTIVE EVENTS LOADER
 * ========================================================================= */

async function loadUserEvents() {
  const container = document.getElementById('dash-events-container');
  if (!container) return;

  const events = (userState && userState.events && userState.events.length) ? userState.events : null;
  if (!events) {
    try {
      const res = await fetch('/api/events');
      const data = await res.json();
      if (!data.success || !data.events || !data.events.length) {
        container.innerHTML = `
          <div class="col-span-full py-4 text-center text-xs text-on-surface-variant italic">
            Hiện tại không có giải đấu đang diễn ra. Hãy theo dõi các thông báo mới từ Quản trị viên!
          </div>
        `;
        return;
      }
      renderEventCards(data.events, container);
    } catch (err) {
      console.error("Failed to load user events:", err);
    }
  } else {
    renderEventCards(events, container);
  }
}

function renderEventCards(eventsList, container) {
  container.innerHTML = eventsList.map(ev => {
    const exerciseName = ev.exercise === 'squat' ? 'Squat' : ev.exercise === 'pushup' ? 'Hít Đất' : 'Toàn Diện';
    const icon = ev.exercise === 'squat' ? 'sports_gymnastics' : ev.exercise === 'pushup' ? 'fitness_center' : 'military_tech';
    const isJoined = Boolean(ev.is_joined);
    const isCompleted = Boolean(ev.is_completed);
    const prog = ev.progress_reps || 0;
    const tgt = ev.target_reps || 100;
    const pct = ev.percent || Math.min(100, Math.round((prog / tgt) * 100));

    return `
      <div class="p-3.5 rounded-xl bg-surface-container hover:bg-surface-container-high transition-all border ${
        isCompleted ? 'border-emerald-500/40 bg-emerald-950/10' : isJoined ? 'border-primary-container/40' : 'border-outline-variant/20'
      } flex flex-col justify-between gap-2.5">
        <div class="flex items-start gap-2.5">
          <div class="w-10 h-10 rounded-lg ${
            isCompleted ? 'bg-emerald-500/20 text-emerald-400' : isJoined ? 'bg-primary-container/20 text-primary-container' : 'bg-tertiary-container/20 text-tertiary-container'
          } flex items-center justify-center shrink-0">
            <span class="material-symbols-outlined text-[20px]">${icon}</span>
          </div>
          <div class="min-w-0 flex-1">
            <div class="flex items-center gap-1.5">
              <h4 class="font-label-lg font-bold text-on-surface text-sm truncate leading-snug">${ev.title}</h4>
            </div>
            <p class="font-body-sm text-[11px] text-on-surface-variant line-clamp-2 mt-0.5 leading-relaxed">${ev.description || ''}</p>
          </div>
        </div>

        <!-- Progress bar for joined events -->
        ${isJoined ? `
          <div class="flex flex-col gap-1 py-0.5">
            <div class="flex items-center justify-between text-[11px] font-mono">
              <span class="text-on-surface-variant">${isCompleted ? 'Đã hoàn tất thử thách' : 'Tiến độ tham gia:'}</span>
              <span class="font-bold ${isCompleted ? 'text-emerald-400' : 'text-primary-container'}">${prog}/${tgt} reps (${pct}%)</span>
            </div>
            <div class="w-full h-1.5 rounded-full bg-surface-container-highest overflow-hidden">
              <div class="h-full rounded-full transition-all duration-500 ${isCompleted ? 'bg-emerald-400' : 'bg-gradient-to-r from-primary-container to-tertiary-container'}" style="width: ${pct}%"></div>
            </div>
          </div>
        ` : ''}

        <div class="flex items-center justify-between pt-1 border-t border-outline-variant/15 text-xs">
          <div class="flex items-center gap-1 font-mono font-bold text-tertiary-container">
            <span>+${ev.reward_elo} ELO</span>
            <span class="text-on-surface-variant text-[11px] font-normal">• ${tgt} reps</span>
          </div>
          ${isCompleted ? `
            <span class="px-2.5 py-1 rounded-lg bg-emerald-500/20 text-emerald-400 font-label-sm text-[11px] font-bold flex items-center gap-1">
              <span class="material-symbols-outlined text-[13px]">check_circle</span>
              <span>ĐÃ ĐẠT</span>
              <img src="/static/icons/trophy.svg" class="w-3.5 h-3.5 inline-block" alt="trophy" />
            </span>
          ` : isJoined ? `
            <button onclick="launchExerciseFromEvent(${ev.id})" class="px-2.5 py-1 rounded-lg bg-primary-container hover:bg-primary-fixed text-on-primary font-label-sm text-[11px] font-bold flex items-center gap-1 transition-colors cursor-pointer shadow-sm">
              <span>Vào Đấu Ngay</span>
              <span class="material-symbols-outlined text-[13px]">play_arrow</span>
            </button>
          ` : `
            <button onclick="joinAndLaunchEvent(${ev.id})" class="px-2.5 py-1 rounded-lg bg-surface-container-high hover:bg-surface-bright text-tertiary-container hover:text-on-surface font-label-sm text-[11px] font-bold flex items-center gap-1 transition-colors cursor-pointer border border-tertiary-container/30 shadow-sm">
              <span>Tham Gia</span>
              <span class="material-symbols-outlined text-[13px]">rocket_launch</span>
            </button>
          `}
        </div>
      </div>
    `;
  }).join('');
}

async function joinAndLaunchEvent(eventId) {
  try {
    const uid = currentUser ? currentUser.id : null;
    const res = await fetch('/api/user/events/join', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: uid, event_id: eventId })
    });
    const data = await res.json();
    if (data.success && data.user_state) {
      userState = data.user_state;
      renderUserState(userState);
    }
  } catch (e) {
    console.warn("Could not join event:", e);
  }
  launchExerciseFromEvent(eventId);
}

function launchExerciseFromEvent(eventIdOrExercise) {
  let ev = null;
  if (userState && userState.events) {
    ev = userState.events.find(e => e.id === eventIdOrExercise || e.id === parseInt(eventIdOrExercise));
  }
  if (ev) {
    activeEvent = ev;
    activeCircuitStep = null;
    const targetEx = (ev.exercise === 'pushup') ? 'pushup' : 'squat';
    switchStudioExercise(targetEx);
    configureStudioForEvent(ev);
  } else {
    activeEvent = null;
    activeCircuitStep = null;
    const targetEx = (eventIdOrExercise === 'pushup') ? 'pushup' : 'squat';
    switchStudioExercise(targetEx);
  }
  switchView('studio');
  if (!webcamStream) {
    toggleStudioWebcam();
  }
}

function renderRankTiersRoadmap() {
  const container = document.getElementById('lead-rank-divisions-container');
  if (!container) return;

  const lang = (typeof currentLang !== 'undefined') ? currentLang : 'en';
  const tiers = (allRankTiers && allRankTiers.length) ? allRankTiers : [];
  if (!tiers.length) return;

  const currentTierId = (userState && userState.user) ? (userState.user.tier_id || 'recruit') : 'recruit';

  container.innerHTML = tiers.map((tier) => {
    const isCurrent = tier.id === currentTierId;
    let localizedName = tier.name;
    let localizedCriteria = tier.criteria;
    if (lang === 'vi') {
      localizedName = tier.name_vi || tier.name;
      localizedCriteria = tier.criteria_vi || tier.criteria;
    } else if (lang === 'zh') {
      localizedName = tier.name_zh || tier.name;
      localizedCriteria = tier.criteria_zh || tier.criteria;
    } else if (lang === 'ja') {
      localizedName = tier.name_ja || tier.name;
      localizedCriteria = tier.criteria_ja || tier.criteria;
    }

    const currentBadge = isCurrent
      ? `<span class="px-2 py-0.5 rounded-full bg-primary-container text-on-primary text-[11px] font-bold tracking-wide uppercase shadow-[0_0_10px_#b7f52b] animate-pulse">CURRENT RANK</span>`
      : `<span class="text-[11px] font-mono text-on-surface-variant">${tier.min_elo}${tier.max_elo === 99999 ? '+' : '–' + tier.max_elo} ELO</span>`;

    const borderClass = isCurrent
      ? `border-2 border-primary-container shadow-[0_0_16px_rgba(183,245,43,0.25)] bg-surface-container-high/80`
      : `border border-outline-variant/20 bg-surface-container/60 hover:border-outline-variant/40`;

    return `
      <div class="p-3.5 rounded-xl ${borderClass} flex items-center justify-between gap-3 transition-all">
        <div class="flex items-center gap-3 min-w-0">
          <div class="w-11 h-11 rounded-xl flex items-center justify-center shrink-0 shadow-md" style="background-color: ${tier.badge_color}25; color: ${tier.badge_color}; border: 1px solid ${tier.badge_color}50;">
            <span class="material-symbols-outlined text-[24px]">${tier.icon}</span>
          </div>
          <div class="min-w-0">
            <div class="flex items-center gap-2">
              <h4 class="font-label-lg font-bold text-on-surface text-sm truncate">${localizedName}</h4>
              <span class="text-[11px] px-1.5 py-0.2 rounded bg-surface-container-lowest text-on-surface-variant font-mono">
                ${tier.min_elo}${tier.max_elo === 99999 ? '+' : ' – ' + tier.max_elo}
              </span>
            </div>
            <p class="font-body-sm text-on-surface-variant text-xs mt-0.5 line-clamp-2 leading-relaxed">${localizedCriteria}</p>
          </div>
        </div>
        <div class="shrink-0 flex items-center justify-end">
          ${currentBadge}
        </div>
      </div>
    `;
  }).join('');
}

function startRoutineFromDashboard() {
  let step = null;
  if (userState && userState.circuit && userState.circuit.steps) {
    step = userState.circuit.steps.find(s => s.status === 'in_progress' && s.exercise !== 'rest');
    if (!step) {
      step = userState.circuit.steps.find(s => s.status !== 'completed' && s.exercise !== 'rest');
    }
  }
  if (step) {
    startCircuitExercise(step.exercise, step.id);
  } else {
    startCircuitExercise('squat');
  }
}

/* =========================================================================
 * 3. USER PROFILE & GAMIFICATION DATA SYNC
 * ========================================================================= */

async function syncUserState() {
  try {
    const uid = currentUser ? currentUser.id : null;
    const url = uid ? `/api/user-state?user_id=${uid}` : '/api/user-state';
    const res = await fetch(url);
    if (!res.ok) return;
    const data = await res.json();
    userState = data;
    renderUserState(data);
  } catch (err) {
    console.warn("Failed to sync user state:", err);
  }
}

function renderUserState(state) {
  if (!state || !state.user) return;
  const u = state.user;
  userState = state;

  const lang = (typeof currentLang !== 'undefined') ? currentLang : 'en';

  // Get localized tier names
  let localizedTier = u.tier || 'Recruit Tier';
  let localizedNextTier = u.next_tier || 'Bronze Tier';
  if (typeof allRankTiers !== 'undefined' && allRankTiers.length) {
    const curTierObj = allRankTiers.find(t => t.name === u.tier || t.id === u.tier_id);
    if (curTierObj) {
      if (lang === 'vi') localizedTier = curTierObj.name_vi || curTierObj.name;
      else if (lang === 'zh') localizedTier = curTierObj.name_zh || curTierObj.name;
      else if (lang === 'ja') localizedTier = curTierObj.name_ja || curTierObj.name;
    }
    const nextTierObj = allRankTiers.find(t => t.name === u.next_tier);
    if (nextTierObj) {
      if (lang === 'vi') localizedNextTier = nextTierObj.name_vi || nextTierObj.name;
      else if (lang === 'zh') localizedNextTier = nextTierObj.name_zh || nextTierObj.name;
      else if (lang === 'ja') localizedNextTier = nextTierObj.name_ja || nextTierObj.name;
    }
  }

  // Sidebar profile
  const nameEl = document.getElementById('user-display-name');
  const eloEl = document.getElementById('user-display-elo');
  const streakEl = document.getElementById('user-streak-badge');
  const daysWord = (lang === 'vi') ? 'Ngày' : (lang === 'zh') ? '天' : (lang === 'ja') ? '日' : 'Days';
  if (nameEl) nameEl.innerText = u.name || 'Vận Động Viên';
  if (eloEl) {
    if (u.role === 'admin' || u.is_admin) {
      eloEl.innerText = `Quản Trị Viên Hệ Thống`;
    } else {
      eloEl.innerText = `${u.elo} ELO · ${localizedTier}`;
    }
  }
  if (streakEl) streakEl.innerText = `${u.streak_days} ${daysWord}`;

  // Topbar athlete avatar and badges
  const headerAvatarMark = document.getElementById('header-user-avatar-mark');
  const headerCallsign = document.getElementById('header-user-callsign');
  const headerTierBadge = document.getElementById('header-user-tier-badge');
  if (headerAvatarMark) {
    headerAvatarMark.innerHTML = getAvatarHTML(u.avatar || u.callsign, 'w-5 h-5 object-contain', (u.name ? u.name.charAt(0).toUpperCase() : 'M'));
  }
  if (headerCallsign) {
    headerCallsign.innerText = u.name || u.callsign || 'Vận động viên';
  }
  if (headerTierBadge) {
    headerTierBadge.innerText = (u.role === 'admin' || u.is_admin) ? 'Admin' : localizedTier;
  }

  // Top streak banner
  const dashStreakHeader = document.getElementById('dash-streak-header');
  const dashStreakFreezes = document.getElementById('dash-streak-freezes');
  if (dashStreakHeader) {
    dashStreakHeader.innerText = u.streak_days || 0;
  }
  if (dashStreakFreezes) {
    const freezeLabel = t('freezes_left') || 'Bảo vệ';
    dashStreakFreezes.innerText = `${freezeLabel}: ${u.streak_freezes !== undefined ? u.streak_freezes : 1}`;
  }

  // Daily Objective bar
  const completed = u.daily_completed || 0;
  const objective = u.daily_objective || 30;
  const pct = Math.min(100, Math.round((completed / objective) * 100));

  const goalText = document.getElementById('dash-goal-text');
  const goalPct = document.getElementById('dash-goal-pct');
  const goalBar = document.getElementById('dash-goal-bar');

  if (goalText) goalText.innerText = `${completed} / ${objective} ${t('valid_reps') || 'Valid Reps'}`;
  if (goalPct) {
    goalPct.innerText = `${pct}%`;
    const ringEl = goalPct.closest('.ring');
    if (ringEl) {
      ringEl.style.background = `conic-gradient(var(--lime) ${pct * 3.6}deg, var(--line) 0deg)`;
    }
  }
  if (goalBar) {
    goalBar.style.width = `${pct}%`;
  }

  // Competitive Rating Card
  const tierNameEl = document.getElementById('dash-tier-name');
  const tierEloEl = document.getElementById('dash-tier-elo');
  const tierTargetText = document.getElementById('dash-tier-target-text');
  const tierNeededText = document.getElementById('dash-tier-needed-text');
  const tierBar = document.getElementById('dash-tier-progress-bar');
  const tierMinLabel = document.getElementById('dash-tier-min-label');
  const tierNextLabel = document.getElementById('dash-tier-next-label');
  const tierIcon = document.getElementById('dash-tier-icon');

  if (tierNameEl) tierNameEl.innerText = localizedTier.toUpperCase();
  if (tierEloEl) tierEloEl.innerText = Number(u.elo || 0).toLocaleString();
  if (tierTargetText) tierTargetText.innerHTML = `${t('target_tier') || 'Target:'} <strong>${localizedNextTier}</strong>`;
  if (tierNeededText) tierNeededText.innerText = `${u.elo_needed} ${t('elo_needed_label') || 'ELO Needed'} (${u.tier_next_elo || 300})`;
  
  const minElo = u.tier_min_elo || 0;
  const nextElo = u.tier_next_elo || 300;
  const tierProgressPct = Math.min(100, Math.max(0, Math.round(((u.elo - minElo) / Math.max(1, nextElo - minElo)) * 100)));
  if (tierBar) tierBar.style.width = `${tierProgressPct}%`;
  if (tierMinLabel) tierMinLabel.innerText = `${localizedTier} (${minElo})`;
  if (tierNextLabel) tierNextLabel.innerText = `${localizedNextTier} (${nextElo})`;
  
  if (tierIcon) {
    const iconMap = {
      recruit: 'shield_person',
      bronze: 'military_tech',
      silver: 'award_star',
      gold: 'workspace_premium',
      platinum: 'diamond',
      diamond: 'stars',
      titan: 'trophy'
    };
    tierIcon.classList.add('material-symbols-outlined');
    tierIcon.innerText = iconMap[u.tier_id] || 'shield_person';
  }

  // Streak danger alert toggle
  const alertToggle = document.getElementById('streak-danger-toggle');
  if (alertToggle && u.alert_enabled !== undefined) {
    alertToggle.checked = Boolean(u.alert_enabled);
  }

  // Handle Administrator Overseer vs Athlete on Leaderboard Page & Settings
  const isAdmin = Boolean(u.is_admin || (u.email && u.email.toLowerCase().includes('admin')) || u.role === 'admin' || u.name === 'Administrator');
  const adminBanner = document.getElementById('lead-admin-banner');
  if (adminBanner) {
    if (isAdmin) adminBanner.classList.remove('hidden');
    else adminBanner.classList.add('hidden');
  }

  // Protect and toggle SMTP mail config card for admin only
  const smtpCard = document.getElementById('admin-smtp-config-card');
  if (smtpCard) {
    if (isAdmin) smtpCard.classList.remove('hidden');
    else smtpCard.classList.add('hidden');
  }

  // Update lead user card elements
  const leadUserName = document.getElementById('lead-user-name');
  const leadUserBadge = document.getElementById('lead-user-tier-badge');
  const leadUserElo = document.getElementById('lead-user-elo');
  const leadUserTargetText = document.getElementById('lead-user-target-text');
  const leadUserNeededText = document.getElementById('lead-user-needed-text');
  const leadUserBar = document.getElementById('lead-user-progress-bar');
  const leadUserMin = document.getElementById('lead-user-min-label');
  const leadUserNext = document.getElementById('lead-user-next-label');
  const leadUserIcon = document.getElementById('lead-user-tier-icon');

  if (leadUserName) leadUserName.innerText = u.name || 'Athlete';
  if (leadUserBadge) leadUserBadge.innerText = localizedTier.toUpperCase();
  if (leadUserElo) leadUserElo.innerText = Number(u.elo || 0).toLocaleString();
  if (leadUserIcon) {
    leadUserIcon.classList.add('material-symbols-outlined');
    leadUserIcon.innerText = tierIcon ? tierIcon.innerText : 'shield_person';
  }

  if (isAdmin) {
    if (leadUserTargetText) leadUserTargetText.innerHTML = `${t('status_label')} <strong class="text-purple-300">${t('system_overseer')}</strong>`;
    if (leadUserNeededText) leadUserNeededText.innerText = t('max_rank_achieved');
    if (leadUserBar) leadUserBar.style.width = `100%`;
    if (leadUserMin) leadUserMin.innerText = `Grandmaster (2500+)`;
    if (leadUserNext) leadUserNext.innerText = `Apex Titan`;
  } else {
    if (leadUserTargetText) leadUserTargetText.innerHTML = `${t('target_tier')} <strong>${localizedNextTier}</strong>`;
    if (leadUserNeededText) leadUserNeededText.innerText = `${u.elo_needed} ${t('elo_needed_label')} (${nextElo})`;
    if (leadUserBar) leadUserBar.style.width = `${tierProgressPct}%`;
    if (leadUserMin) leadUserMin.innerText = `${localizedTier} (${minElo})`;
    if (leadUserNext) leadUserNext.innerText = `${localizedNextTier} (${nextElo})`;
  }

  // Dashboard AI Biometric Assessment Card
  const bmiDisplay = document.getElementById('dash-ai-bmi-display');
  const daysDisplay = document.getElementById('dash-ai-days-display');
  const goalDisplay = document.getElementById('dash-ai-goal-display');
  const assessSnippet = document.getElementById('dash-ai-assessment-snippet');
  const hwDisplay = document.getElementById('dash-ai-hw-display');
  const recsList = document.getElementById('dash-ai-recommendations-list');

  if (hwDisplay) {
    hwDisplay.innerText = `${u.height_cm || 172}cm • ${u.weight_kg || 65}kg`;
  }

  if (u.height_cm && u.weight_kg) {
    const hM = u.height_cm / 100.0;
    const bmiNum = u.weight_kg / (hM * hM);
    const bmiVal = bmiNum.toFixed(1);
    let catKey = 'bmi_normal';
    if (bmiNum < 18.5) catKey = 'bmi_underweight';
    else if (bmiNum < 25.0) catKey = 'bmi_normal';
    else if (bmiNum < 30.0) catKey = 'bmi_overweight';
    else catKey = 'bmi_obese';
    const bmiCategory = t(catKey) || 'Lý tưởng';
    if (bmiDisplay) bmiDisplay.innerText = `${bmiVal} • ${bmiCategory}`;
  } else {
    if (bmiDisplay) bmiDisplay.innerText = '21.9 • Lý tưởng';
  }

  if (daysDisplay) {
    const daysFmt = t('days_per_week_fmt') || '{n} ngày/tuần';
    daysDisplay.innerText = daysFmt.replace('{n}', u.days_per_week || 4);
  }
  if (goalDisplay) {
    const goalMap = {
      strength: t('goal_strength') || 'Sức Mạnh',
      hypertrophy: t('goal_hypertrophy') || 'Tăng Cơ',
      endurance: t('goal_endurance') || 'Sức Bền',
      mobility: t('goal_mobility') || 'Linh Hoạt',
      calisthenics: 'Calisthenics',
      weight_loss: t('goal_weight_loss') || 'Giảm Cân',
      general_health: t('goal_general_health') || 'Thể Lực'
    };
    goalDisplay.innerText = goalMap[u.fitness_goal] || goalMap[u.training_goal] || (u.fitness_goal ? u.fitness_goal.toUpperCase() : (t('goal_strength') || 'Sức Mạnh'));
  }
  if (assessSnippet) {
    if (u.ai_assessment && u.ai_assessment.trim().length > 0) {
      assessSnippet.innerText = u.ai_assessment;
    } else {
      assessSnippet.innerText = 'Chưa có đánh giá thể trạng chuyên sâu. Hãy bấm "Tư vấn lại với AI" để hệ thống phân tích góc khớp và tạo giáo án phù hợp với bạn!';
    }
  }

  if (recsList) {
    let recs = [];
    if (u.custom_circuit_json) {
      try {
        const parsed = JSON.parse(u.custom_circuit_json);
        if (parsed.recommendations && Array.isArray(parsed.recommendations)) {
          recs = parsed.recommendations;
        }
      } catch (e) {}
    }
    if (!recs.length) {
      recs = [
        'Quay ngang để camera so sánh độ cao của hông và gối.',
        'Giữ cột sống trung tính, siết cơ bụng khi hạ người để giải phóng áp lực đĩa đệm thắt lưng.',
        'Duy trì nhịp thở: Hít sâu bằng mũi khi hạ người, thở mạnh bằng miệng khi phát lực đẩy lên.'
      ];
    }
    recsList.innerHTML = recs.map(r => `<li>${r}</li>`).join('');
  }

  // Ghost Duel Stats (Dashboard & Dedicated Ghost Arena)
  if (state.yesterday) {
    const hasPast = Boolean(state.yesterday.has_past_session && state.yesterday.reps > 0);
    const yReps = hasPast ? state.yesterday.reps : 0;
    const tReps = hasPast ? (state.yesterday.reps + (state.yesterday.delta_needed || 2)) : 15;
    const deltaText = hasPast ? `+${state.yesterday.delta_needed || 2} ${t('reps_to_defeat')}` : t('to_lock');
    const yForm = hasPast ? `${state.yesterday.form_score}%` : '--';
    const yDepth = hasPast ? `${Math.round(state.yesterday.avg_depth)}° Parallel` : '--';

    const dGhostReps = document.getElementById('dash-ghost-reps');
    const dTargetReps = document.getElementById('dash-target-reps');
    const dTargetDelta = document.getElementById('dash-target-delta');
    const dGhostForm = document.getElementById('dash-ghost-form');

    if (dGhostReps) dGhostReps.innerText = hasPast ? yReps : '0';
    if (dTargetReps) dTargetReps.innerText = tReps;
    if (dTargetDelta) dTargetDelta.innerText = deltaText;
    if (dGhostForm) dGhostForm.innerText = yForm;

    const gvYesterdayReps = document.getElementById('ghost-view-yesterday-reps');
    const gvTargetReps = document.getElementById('ghost-view-target-reps');
    const gvDelta = document.getElementById('ghost-view-delta');
    const gvForm = document.getElementById('ghost-view-form');
    const gvDepth = document.getElementById('ghost-view-depth');

    if (gvYesterdayReps) gvYesterdayReps.innerText = hasPast ? yReps : '0';
    if (gvTargetReps) gvTargetReps.innerText = tReps;
    if (gvDelta) gvDelta.innerText = deltaText;
    if (gvForm) gvForm.innerText = hasPast ? `${yForm} ${t('average_label')}` : '--';
    if (gvDepth) gvDepth.innerText = yDepth;
  }

  // Streak Guardian Card Stats
  const guardianStreak = document.getElementById('dash-guardian-streak');
  const guardianBest = document.getElementById('dash-guardian-best');
  const guardianFreezes = document.getElementById('dash-guardian-freezes');
  if (guardianStreak) guardianStreak.innerText = `${u.streak_days} ${daysWord}`;
  if (guardianBest) guardianBest.innerText = `${u.personal_best_streak || u.streak_days || 0} ${daysWord}`;
  if (guardianFreezes) guardianFreezes.innerText = `${t('freezes_left')}: ${u.streak_freezes !== undefined ? u.streak_freezes : 1}/${u.max_freezes || 2}`;

  // Render 7 Rank Divisions roadmap
  renderRankTiersRoadmap();

  // Leaderboard dynamic list
  if (state.leaderboard) {
    renderLeaderboard(state.leaderboard);
  }

  // Render Dynamic Circuit Steps (Micro-Circuit Routine)
  if (state.circuit) {
    renderCircuitSteps(state.circuit);
  }

  // Render Real-time Monthly Activity Heatmap
  fetchAndRenderMonthlyHeatmap(heatmapYear, heatmapMonth);

  // Render Ghost History & Matchups
  loadGhostArenaData();
}

/* =========================================================================
 * 3.0 LEADERBOARDS & ATHLETE PROFILE POPOVER / MODAL CONTROLLER
 * ========================================================================= */

let currentLeaderboardTab = 'weekly';
let currentLeaderboardList = [];
let selectedAthleteForModal = null;

async function switchLeaderboardTab(tabType) {
  currentLeaderboardTab = tabType;
  
  // Update button active states
  const tabs = ['weekly', 'global', 'friends'];
  tabs.forEach(tName => {
    const btn = document.getElementById(`btn-lead-${tName}`);
    if (btn) {
      if (tName === tabType) {
        btn.classList.add('active');
      } else {
        btn.classList.remove('active');
      }
    }
  });

  const uid = (currentUser && currentUser.id) ? currentUser.id : ((userState && userState.user) ? userState.user.id : '');
  try {
    const res = await fetch(`/api/leaderboard?type=${tabType}&user_id=${uid}`);
    if (!res.ok) return;
    const data = await res.json();
    if (data.success && data.leaderboard) {
      renderLeaderboard(data.leaderboard, tabType);
    }
  } catch (err) {
    console.warn("Failed to switch leaderboard tab:", err);
  }
}

function filterLeaderboard(tabType) {
  switchLeaderboardTab(tabType);
}

window.filterLeaderboard = filterLeaderboard;
window.switchLeaderboardTab = switchLeaderboardTab;

function renderLeaderboard(list, tabType = currentLeaderboardTab) {
  const container = document.getElementById('dash-leaderboard-list');
  if (!container || !list) return;

  currentLeaderboardList = list;
  const lang = (typeof currentLang !== 'undefined') ? currentLang : 'en';
  const repsWord = t('reps') || 'Reps';
  const daysWord = (lang === 'vi') ? 'Ngày' : (lang === 'zh') ? '天' : (lang === 'ja') ? '日' : 'Days';

  container.innerHTML = list.map((item, idx) => {
    const isUser = item.is_user || (currentUser && item.name && item.name.includes(currentUser.name));
    const rankNo = item.rank || idx + 1;

    // Rank Medal / Number coloring
    let rankBadgeStyle = 'text-on-surface-variant';
    if (rankNo === 1) rankBadgeStyle = 'text-amber-400 font-extrabold text-base';
    else if (rankNo === 2) rankBadgeStyle = 'text-slate-300 font-bold';
    else if (rankNo === 3) rankBadgeStyle = 'text-amber-600 font-bold';

    // Tier badge configuration
    const tierColor = item.tier_color || '#94a3b8';
    const tierIcon = item.tier_icon || 'shield_person';
    let tierName = item.tier_name || 'Recruit Tier';
    if (lang === 'vi' && item.tier_name_vi) tierName = item.tier_name_vi;
    else if (lang === 'zh' && item.tier_name_zh) tierName = item.tier_name_zh;
    else if (lang === 'ja' && item.tier_name_ja) tierName = item.tier_name_ja;

    // Athlete tier pill
    const tierPill = `
      <span class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-bold shrink-0 tracking-tight" style="background-color: ${tierColor}20; color: ${tierColor}; border: 1px solid ${tierColor}40;">
        <span class="material-symbols-outlined text-[12px] leading-none">${tierIcon}</span>
        <span>${tierName}</span>
      </span>
    `;

    // Row styles
    const rowClass = isUser
      ? 'p-2.5 rounded-xl bg-primary-container/20 border-2 border-primary-container flex items-center justify-between shadow-[0_0_16px_rgba(183,245,43,0.2)] transform scale-[1.01] transition-all cursor-pointer hover:bg-primary-container/30'
      : 'p-2.5 rounded-xl bg-surface-container flex items-center justify-between transition-all cursor-pointer hover:bg-surface-container-high/90 hover:scale-[1.005]';

    const athleteKey = item.id || `ath-${idx}`;

    return `
      <div class="${rowClass}" onclick="openAthletePopover(event, '${athleteKey}')" title="${t('view_athlete_details') || 'Click to view athlete card'}">
        <div class="flex items-center gap-3 min-w-0 flex-1">
          <span class="font-label-md ${rankBadgeStyle} w-5 text-center shrink-0 font-mono">${rankNo}</span>
          <div class="w-9 h-9 rounded-full flex items-center justify-center font-bold text-xs shrink-0 shadow-sm overflow-hidden" style="background-color: ${tierColor}30; color: ${isUser ? '#ffffff' : tierColor}; border: 1.5px solid ${tierColor};">
            ${getAvatarHTML(item.avatar || item.callsign, 'w-5 h-5 object-contain', item.avatar || 'AT')}
          </div>
          <div class="flex flex-col min-w-0 flex-1">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="font-label-md text-sm font-semibold truncate ${isUser ? 'text-primary-container font-bold' : 'text-on-surface'}">${item.name}</span>
              ${tierPill}
            </div>
            <span class="font-label-sm text-xs ${isUser ? 'text-tertiary-container' : 'text-on-surface-variant'} mt-0.5 flex items-center gap-1.5 flex-wrap">
              <span>${item.reps} ${repsWord}</span>
              <span>•</span>
              <span class="inline-flex items-center gap-0.5"><img src="/static/icons/fire.svg" class="w-3.5 h-3.5 inline-block" alt="streak" /> ${item.streak} ${daysWord}</span>
              ${item.country ? `<span>•</span> ${renderCountryBadge(item.country)}` : ''}
            </span>
          </div>
        </div>
        <div class="flex flex-col items-end shrink-0 pl-2">
          <span class="font-label-md ${isUser ? 'text-primary-container' : 'text-on-surface'} font-extrabold text-sm font-mono">${(item.elo || 0).toLocaleString()}</span>
          <span class="text-[10px] text-on-surface-variant font-mono">ELO</span>
        </div>
      </div>
    `;
  }).join('');
}

function openAthletePopover(event, athleteKey) {
  if (event) {
    event.stopPropagation();
  }

  const popover = document.getElementById('leaderboard-profile-popover');
  if (!popover) return;

  const athlete = currentLeaderboardList.find(a => (a.id && a.id === athleteKey) || a.name === athleteKey) 
    || currentLeaderboardList.find(a => String(a.rank) === String(athleteKey))
    || (userState ? userState.user : null);

  if (!athlete) return;
  selectedAthleteForModal = athlete;

  const lang = (typeof currentLang !== 'undefined') ? currentLang : 'en';
  const repsWord = t('reps') || 'Reps';
  const daysWord = (lang === 'vi') ? 'Ngày' : (lang === 'zh') ? '天' : (lang === 'ja') ? '日' : 'Days';

  const tierColor = athlete.tier_color || '#94a3b8';
  const tierIcon = athlete.tier_icon || 'shield_person';
  let tierName = athlete.tier_name || 'Recruit Tier';
  if (lang === 'vi' && athlete.tier_name_vi) tierName = athlete.tier_name_vi;
  else if (lang === 'zh' && athlete.tier_name_zh) tierName = athlete.tier_name_zh;
  else if (lang === 'ja' && athlete.tier_name_ja) tierName = athlete.tier_name_ja;

  // Populate popover
  const pAvatar = document.getElementById('popover-avatar');
  const pName = document.getElementById('popover-name');
  const pCountry = document.getElementById('popover-country');
  const pCallsign = document.getElementById('popover-callsign');
  const pTierBadge = document.getElementById('popover-tier-badge');
  const pElo = document.getElementById('popover-elo');
  const pStats = document.getElementById('popover-stats');
  const pForm = document.getElementById('popover-form');

  if (pAvatar) {
    pAvatar.innerHTML = getAvatarHTML(athlete.avatar || athlete.callsign, 'w-6 h-6 object-contain', 'AT');
    pAvatar.style.backgroundColor = `${tierColor}30`;
    pAvatar.style.color = tierColor;
    pAvatar.style.border = `1.5px solid ${tierColor}`;
  }
  if (pName) pName.innerText = athlete.name;
  if (pCountry) pCountry.innerHTML = renderCountryBadge(athlete.country || 'Toàn cầu');
  if (pCallsign) pCallsign.innerText = athlete.callsign || 'AT';

  if (pTierBadge) {
    pTierBadge.style.backgroundColor = `${tierColor}25`;
    pTierBadge.style.color = tierColor;
    pTierBadge.style.border = `1px solid ${tierColor}50`;
    pTierBadge.innerHTML = `<span class="material-symbols-outlined text-[14px]">${tierIcon}</span> <span>${tierName}</span>`;
  }
  if (pElo) pElo.innerText = `${Number(athlete.elo || 0).toLocaleString()} ELO`;
  if (pStats) pStats.innerHTML = `<span class="inline-flex items-center gap-1"><img src="/static/icons/fire.svg" class="w-3.5 h-3.5 inline-block" alt="streak" /> ${athlete.streak || 0} ${daysWord}</span> • ${athlete.reps || 0} ${repsWord}`;
  if (pForm) pForm.innerText = `${athlete.form_score || 96.0}% MediaPipe`;

  // Position popover next to target row
  const targetEl = event.currentTarget || event.target;
  const rect = targetEl.getBoundingClientRect();
  
  let topPos = rect.top + window.scrollY;
  let leftPos = rect.right + 12;

  // Viewport clamping
  if (leftPos + 290 > window.innerWidth) {
    leftPos = Math.max(12, rect.left - 296);
  }
  if (topPos + 260 > window.innerHeight + window.scrollY) {
    topPos = Math.max(12, window.innerHeight + window.scrollY - 270);
  }

  popover.style.top = `${Math.max(64, topPos)}px`;
  popover.style.left = `${Math.max(12, leftPos)}px`;
  popover.classList.remove('hidden');
}

function closeAthletePopover() {
  const popover = document.getElementById('leaderboard-profile-popover');
  if (popover) {
    popover.classList.add('hidden');
  }
}

function openAthleteFullProfileFromPopover() {
  closeAthletePopover();
  if (selectedAthleteForModal) {
    openAthleteFullProfile(selectedAthleteForModal);
  }
}

function openMyProfileModal() {
  closeAthletePopover();
  const u = (userState && userState.user) ? userState.user : currentUser;
  if (!u) {
    switchView('settings');
    return;
  }

  // Build full current user athlete model
  const lang = (typeof currentLang !== 'undefined') ? currentLang : 'en';
  let tierObj = (typeof allRankTiers !== 'undefined' && allRankTiers.length) 
    ? allRankTiers.find(t => t.name === u.tier || t.id === u.tier_id) 
    : null;

  const userModel = {
    ...u,
    is_user: true,
    avatar: u.avatar || u.callsign || 'AT',
    country: u.country || 'Việt Nam',
    reps: u.daily_completed || 0,
    streak: u.streak_days || 0,
    best_streak: u.personal_best_streak || u.streak_days || 0,
    tier_color: tierObj ? tierObj.badge_color : '#eab308',
    tier_icon: tierObj ? tierObj.icon : 'workspace_premium',
    tier_name: u.tier || 'Gold Tier',
    tier_name_vi: tierObj ? (tierObj.name_vi || u.tier) : u.tier,
    tier_min_elo: u.tier_min_elo || 0,
    tier_next_elo: u.tier_next_elo || 300,
    elo_needed: u.elo_needed !== undefined ? u.elo_needed : 0
  };

  renderProfileModalContent(userModel, true);
  const modal = document.getElementById('modal-athlete-profile');
  if (modal) modal.classList.remove('hidden');
}

function openAthleteFullProfile(athlete) {
  closeAthletePopover();
  if (!athlete) return;

  const isUser = Boolean(athlete.is_user || (currentUser && athlete.name && athlete.name.includes(currentUser.name)));
  renderProfileModalContent(athlete, isUser);
  const modal = document.getElementById('modal-athlete-profile');
  if (modal) modal.classList.remove('hidden');
}

function openAthleteProfileModal(athleteOrId) {
  if (!athleteOrId || (currentUser && athleteOrId === currentUser.id)) {
    openMyProfileModal();
  } else if (typeof athleteOrId === 'object') {
    openAthleteFullProfile(athleteOrId);
  } else {
    const found = currentLeaderboardList.find(a => a.id === athleteOrId || a.id === `user-${athleteOrId}`);
    if (found) {
      openAthleteFullProfile(found);
    } else {
      openMyProfileModal();
    }
  }
}

window.openAthleteProfileModal = openAthleteProfileModal;
window.openMyProfileModal = openMyProfileModal;
window.logout = logoutUser;
window.logoutUser = logoutUser;

function closeAthleteProfileModal() {
  const modal = document.getElementById('modal-athlete-profile');
  if (modal) modal.classList.add('hidden');
}

function renderProfileModalContent(athlete, isMyProfile) {
  const lang = (typeof currentLang !== 'undefined') ? currentLang : 'en';
  const repsWord = t('reps') || 'Reps';
  const daysWord = (lang === 'vi') ? 'Ngày' : (lang === 'zh') ? '天' : (lang === 'ja') ? '日' : 'Days';

  const tierColor = athlete.tier_color || '#94a3b8';
  const tierIcon = athlete.tier_icon || 'shield_person';
  let tierName = athlete.tier_name || 'Recruit Tier';
  if (lang === 'vi' && athlete.tier_name_vi) tierName = athlete.tier_name_vi;
  else if (lang === 'zh' && athlete.tier_name_zh) tierName = athlete.tier_name_zh;
  else if (lang === 'ja' && athlete.tier_name_ja) tierName = athlete.tier_name_ja;

  // Avatar & Rings
  const avatarRing = document.getElementById('profile-modal-avatar-ring');
  const avatarText = document.getElementById('profile-modal-avatar-text');
  const miniBadge = document.getElementById('profile-modal-tier-mini-badge');

  if (avatarRing) {
    avatarRing.style.borderColor = tierColor;
    avatarRing.style.backgroundColor = `${tierColor}25`;
    avatarRing.style.color = tierColor;
    avatarRing.style.boxShadow = `0 0 24px ${tierColor}40`;
  }
  if (avatarText) avatarText.innerHTML = getAvatarHTML(athlete.avatar || athlete.callsign, 'w-10 h-10 object-contain', 'M');
  if (miniBadge) {
    miniBadge.innerHTML = `<span class="material-symbols-outlined text-[16px]" style="color: ${tierColor}">${tierIcon}</span>`;
  }

  // Header texts
  const mName = document.getElementById('profile-modal-name');
  const mCallsignCountry = document.getElementById('profile-modal-callsign-country');
  const mRoleBadge = document.getElementById('profile-modal-role-badge');
  const mEmail = document.getElementById('profile-modal-email');

  if (mName) mName.innerText = athlete.name;
  if (mCallsignCountry) mCallsignCountry.innerHTML = `Callsign: ${athlete.callsign || 'AT'} • ${renderCountryBadge(athlete.country || 'Toàn cầu')}`;
  if (mEmail) {
    if (isMyProfile && athlete.email) {
      mEmail.innerText = athlete.email;
    } else {
      mEmail.innerText = `${(athlete.callsign || 'ath').toLowerCase()}@streakfit.athlete`;
    }
  }
  if (mRoleBadge) {
    const isAdmin = athlete.role === 'admin' || (athlete.email && athlete.email.toLowerCase().includes('admin'));
    if (isAdmin) {
      mRoleBadge.innerText = t('system_overseer') || 'Quản Trị Viên Hệ Thống';
      mRoleBadge.className = "px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-purple-500/20 text-purple-300 border border-purple-500/40";
    } else {
      mRoleBadge.innerText = isMyProfile ? (t('verified_athlete') || 'Vận Động Viên (Bạn)') : (t('global_athlete') || 'Vận Động Viên Toàn Cầu');
      mRoleBadge.className = "px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-primary-container/20 text-primary-container border border-primary-container/30";
    }
  }

  // Tier Badge & Progression
  const mTierBadge = document.getElementById('profile-modal-tier-badge');
  const mElo = document.getElementById('profile-modal-elo');
  const mNextTarget = document.getElementById('profile-modal-next-target');
  const mProgressBar = document.getElementById('profile-modal-progress-bar');
  const mMinLabel = document.getElementById('profile-modal-min-label');
  const mNeededLabel = document.getElementById('profile-modal-needed-label');
  const mNextLabel = document.getElementById('profile-modal-next-label');

  if (mTierBadge) {
    mTierBadge.style.backgroundColor = `${tierColor}20`;
    mTierBadge.style.color = tierColor;
    mTierBadge.style.borderColor = `${tierColor}50`;
    mTierBadge.innerHTML = `<span class="material-symbols-outlined text-[16px]">${tierIcon}</span> <span>${tierName}</span>`;
  }
  if (mElo) mElo.innerText = Number(athlete.elo || 0).toLocaleString();

  const minElo = athlete.tier_min_elo || 0;
  const nextElo = athlete.tier_next_elo || 300;
  const neededElo = athlete.elo_needed !== undefined ? athlete.elo_needed : Math.max(0, nextElo - (athlete.elo || 0));
  const progressPct = Math.min(100, Math.max(0, Math.round((((athlete.elo || 0) - minElo) / Math.max(1, nextElo - minElo)) * 100)));

  if (mProgressBar) mProgressBar.style.width = `${progressPct}%`;
  if (mMinLabel) mMinLabel.innerText = `${tierName} (${minElo})`;
  if (mNeededLabel) mNeededLabel.innerText = neededElo > 0 ? `+${neededElo} ELO` : 'MAX';
  if (mNextLabel) mNextLabel.innerText = `${athlete.next_tier || 'Tier tiếp theo'} (${nextElo})`;
  if (mNextTarget) mNextTarget.innerHTML = `Mục tiêu: <strong>${athlete.next_tier || 'Thăng Hạng'}</strong>`;

  // Biometrics
  const mAge = document.getElementById('profile-modal-age');
  const mHeight = document.getElementById('profile-modal-height');
  const mWeight = document.getElementById('profile-modal-weight');
  const mBmi = document.getElementById('profile-modal-bmi');
  const mGoal = document.getElementById('profile-modal-goal');
  const mAccuracy = document.getElementById('profile-modal-accuracy');

  if (mAge) mAge.innerText = athlete.age ? `${athlete.age}` : '24';
  if (mHeight) mHeight.innerText = athlete.height_cm ? `${athlete.height_cm} cm` : '172 cm';
  if (mWeight) mWeight.innerText = athlete.weight_kg ? `${athlete.weight_kg} kg` : '65 kg';

  const hM = (athlete.height_cm || 172) / 100.0;
  const wKg = athlete.weight_kg || 65;
  const bmiVal = (wKg / (hM * hM)).toFixed(1);
  let bmiDesc = 'Bình thường';
  if (bmiVal < 18.5) bmiDesc = 'Gầy';
  else if (bmiVal < 24.9) bmiDesc = 'Lý tưởng';
  else if (bmiVal < 29.9) bmiDesc = 'Thừa cân';
  else bmiDesc = 'Tiền béo phì';

  if (mBmi) mBmi.innerText = `${bmiVal} (${bmiDesc})`;
  if (mGoal) {
    const goalMap = {
      strength: 'Sức Mạnh (Strength)',
      endurance: 'Sức Bền (Endurance)',
      mobility: 'Linh Hoạt (Mobility)',
      calisthenics: 'Calisthenics'
    };
    mGoal.innerText = goalMap[athlete.fitness_goal] || (athlete.fitness_goal ? athlete.fitness_goal.toUpperCase() : 'Sức Mạnh (Strength)');
  }
  if (mAccuracy) mAccuracy.innerText = `${athlete.form_score || 96.5}% MediaPipe`;

  // Streaks & Reps
  const mStreak = document.getElementById('profile-modal-streak');
  const mBestStreak = document.getElementById('profile-modal-best-streak');
  const mReps = document.getElementById('profile-modal-reps');

  if (mStreak) mStreak.innerText = `${athlete.streak || 0} ${daysWord}`;
  if (mBestStreak) mBestStreak.innerText = `${athlete.best_streak || athlete.streak || 0} ${daysWord}`;
  if (mReps) mReps.innerText = `${Number(athlete.reps || 0).toLocaleString()} Reps`;

  // Toggle footer action buttons
  const myActions = document.getElementById('profile-modal-my-actions');
  const otherActions = document.getElementById('profile-modal-other-actions');

  if (myActions && otherActions) {
    if (isMyProfile) {
      myActions.classList.remove('hidden');
      otherActions.classList.add('hidden');
    } else {
      myActions.classList.add('hidden');
      otherActions.classList.remove('hidden');
    }
  }
}

function recalibrateFromProfile() {
  closeAthleteProfileModal();
  openAiOnboardingModal();
}

function goToSettingsFromProfile() {
  closeAthleteProfileModal();
  switchView('settings');
}

function challengeAthleteFromProfile() {
  closeAthleteProfileModal();
  switchView('ghost');
  showNotificationToast(`Đã nạp dữ liệu bóng của ${selectedAthleteForModal ? selectedAthleteForModal.name : 'đối thủ'} vào Đấu Bản Sao!`, 'info');
}

// Global outside click listener to close popover card
document.addEventListener('click', function(e) {
  const popover = document.getElementById('leaderboard-profile-popover');
  if (popover && !popover.classList.contains('hidden')) {
    if (!popover.contains(e.target)) {
      popover.classList.add('hidden');
    }
  }
});

/* =========================================================================
 * 3.1 DYNAMIC CIRCUIT ROUTINE (MICRO-CIRCUIT) CONTROLLER
 * ========================================================================= */

function renderCircuitSteps(circuit) {
  const container = document.getElementById('dash-circuit-steps-container');
  if (!container || !circuit) return;

  const manifestTag = document.getElementById('dash-circuit-manifest-tag');
  const totalTime = document.getElementById('dash-circuit-total-time');
  const xpBounty = document.getElementById('dash-circuit-xp-bounty');

  const dayStr = String(circuit.day || 1).padStart(2, '0');
  const planName = circuit.plan_name || (userState && userState.active_plan ? userState.active_plan.name : 'Giáo Án Sức Mạnh');
  if (manifestTag) manifestTag.innerText = `${planName} • Buổi ${dayStr}/07`;
  if (totalTime) totalTime.innerHTML = `<img src="/static/icons/timer.svg" class="w-3.5 h-3.5 inline-block mr-1" alt="time" />${circuit.total_time_mins || 18} <span data-i18n="mins_total">${t('mins_total') || 'Phút Tập'}</span>`;
  if (xpBounty) xpBounty.innerHTML = `<img src="/static/icons/bolt.svg" class="w-3.5 h-3.5 inline-block mr-1" alt="xp" />+${circuit.xp_bounty || 250} <span data-i18n="xp_bounty">${t('xp_bounty') || 'Điểm Kinh Nghiệm'}</span>`;

  const steps = circuit.steps || [];

  // Update Quick Card 3 (Today's Structured Routine)
  const quickTitle = document.getElementById('dash-quick-routine-title');
  const quickTime = document.getElementById('dash-quick-routine-time');
  const quickPills = document.getElementById('dash-quick-routine-pills');

  const lang = (typeof currentLang !== 'undefined') ? currentLang : 'vi';
  const dayPrefix = (lang === 'vi') ? 'Ngày' : (lang === 'zh') ? '第' : (lang === 'ja') ? 'Day' : 'Day';
  const daySuffix = (lang === 'zh') ? '天' : '';

  if (quickTitle) {
    quickTitle.innerText = `${dayPrefix} ${dayStr}${daySuffix}: ${circuit.title || (lang === 'vi' ? 'Khởi Động & Cân Chỉnh Động Học' : 'Biomechanics Calibration')}`;
  }
  if (quickTime) {
    quickTime.innerText = `<img src="/static/icons/timer.svg" class="w-3.5 h-3.5 inline-block mr-1" alt="time" />${circuit.total_time_mins || 15} ${t('mins_total') || 'Phút Tập'}`;
  }
  if (quickPills && steps.length) {
    quickPills.innerHTML = steps.map(st => {
      if (st.status === 'completed') {
        return `<span class="px-2 py-0.5 rounded bg-tertiary-container/20 text-tertiary font-label-sm text-xs flex items-center gap-1">
          <span class="material-symbols-outlined text-[12px]">done</span> ${(st.exercise || '').toUpperCase()} ${st.completed}/${st.target}
        </span>`;
      } else if (st.status === 'in_progress') {
        return `<span class="px-2 py-0.5 rounded bg-primary-container/20 text-primary-container font-label-sm text-xs flex items-center gap-1">
          <span class="w-1.5 h-1.5 rounded-full bg-primary-container animate-pulse"></span> ${(st.exercise || '').toUpperCase()} (${st.completed || 0}/${st.target})
        </span>`;
      } else if (st.exercise === 'rest') {
        return `<span class="px-2 py-0.5 rounded bg-surface-container text-on-surface-variant font-label-sm text-xs">Nghỉ ${st.duration_sec || 60}s</span>`;
      } else {
        return `<span class="px-2 py-0.5 rounded bg-surface-container text-on-surface-variant font-label-sm text-xs">${(st.exercise || '').toUpperCase()} ${st.target}x</span>`;
      }
    }).join('');
  }

  if (!steps.length) {
    const defaultSteps = [
      { id: 1, exercise: 'squat', title: '15x Bodyweight Squats (Hông ngang hoặc thấp hơn gối)', target: 15, status: 'in_progress', completed: 0, form_score: 0 },
      { id: 2, exercise: 'pushup', title: '12x Push-ups (Khóa Trục Cột Sống)', target: 12, status: 'upcoming', completed: 0, form_score: 0 },
      { id: 3, exercise: 'rest', title: '60s Nghỉ Phục Hồi & Bù Nước', duration_sec: 60, status: 'upcoming' },
      { id: 4, exercise: 'squat', title: '10x Squats Giữ Nhịp Điệu (Tempo Squat)', target: 10, status: 'upcoming', completed: 0, form_score: 0 }
    ];
    circuit.steps = defaultSteps;
    steps.push(...defaultSteps);
  }

  container.innerHTML = steps.map((s, idx) => {
    const isCompleted = s.status === 'completed';
    const isInProgress = s.status === 'in_progress';
    const isRest = s.exercise === 'rest';

    if (isCompleted) {
      return `
        <div class="p-3.5 rounded-xl bg-surface-container flex items-center justify-between border border-tertiary-container/30">
          <div class="flex items-center gap-3 min-w-0">
            <div class="w-8 h-8 rounded-full bg-tertiary-container/20 text-tertiary flex items-center justify-center shrink-0">
              <span class="material-symbols-outlined text-[18px]">check_circle</span>
            </div>
            <div class="flex flex-col min-w-0">
              <span class="font-label-md text-on-surface font-bold truncate">${s.title}</span>
              <span class="text-xs text-tertiary font-semibold">${s.completed || s.target} / ${s.target || s.completed} reps • ${s.form_score || 94}% Độ Chuẩn Form</span>
            </div>
          </div>
          <span class="px-2.5 py-1 rounded bg-tertiary-container/20 text-tertiary font-label-sm text-xs font-bold shrink-0">Đã Xong ✓</span>
        </div>
      `;
    }

    if (isInProgress) {
      return `
        <div class="p-3.5 rounded-xl bg-primary-container/10 border-2 border-primary-container flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-[0_0_16px_rgba(183,245,43,0.15)]">
          <div class="flex items-center gap-3 min-w-0">
            <div class="w-8 h-8 rounded-full bg-primary flex items-center justify-center text-on-primary font-bold text-xs shrink-0 animate-pulse">
              ${idx + 1}
            </div>
            <div class="flex flex-col min-w-0">
              <span class="font-label-md text-primary-container font-extrabold truncate">${s.title}</span>
              <span class="text-xs text-on-surface-variant">${s.completed || 0} / ${s.target || 12} Reps • Bước ${idx + 1}/${steps.length}</span>
            </div>
          </div>
          <button onclick="startCircuitExercise('${s.exercise || 'squat'}', ${s.id})" class="px-3.5 py-1.5 rounded-lg bg-primary-container hover:bg-primary-fixed text-on-primary font-label-sm font-bold shadow-md transition-all flex items-center justify-center gap-1.5 cursor-pointer shrink-0">
            <span class="material-symbols-outlined text-[16px]">play_arrow</span>
            <span>Tập Ngay</span>
          </button>
        </div>
      `;
    }

    // Upcoming
    return `
      <div class="p-3.5 rounded-xl bg-surface-container/60 border border-outline-variant/15 flex items-center justify-between">
        <div class="flex items-center gap-3 min-w-0">
          <div class="w-8 h-8 rounded-full bg-surface-container-high text-on-surface-variant flex items-center justify-center font-bold text-xs shrink-0">
            ${isRest ? '<img src="/static/icons/timer.svg" class="w-4 h-4 inline-block" alt="rest" />' : idx + 1}
          </div>
          <div class="flex flex-col min-w-0">
            <span class="font-label-md text-on-surface-variant font-medium truncate">${s.title}</span>
            <span class="text-xs text-on-surface-variant/70">${isRest ? `${s.duration_sec || 60}s Nghỉ ngơi` : `Mục tiêu: ${s.target || 10} reps`}</span>
          </div>
        </div>
        <button onclick="startCircuitExercise('${s.exercise || 'squat'}', ${s.id})" class="px-2.5 py-1 rounded bg-surface-container-high hover:bg-surface-bright text-on-surface-variant hover:text-on-surface font-label-sm text-xs transition-colors cursor-pointer shrink-0">
          ${isRest ? 'Nghỉ' : 'Tập Bước Này'}
        </button>
      </div>
    `;
  }).join('');
}

function startCircuitExercise(ex, stepId) {
  if (ex === 'rest') {
    showNotificationToast('Nghỉ ngơi 60s và nạp nước để cơ bắp phục hồi!', 'info');
    return;
  }

  let step = null;
  if (userState && userState.circuit && userState.circuit.steps) {
    if (stepId !== undefined) {
      step = userState.circuit.steps.find(s => s.id === stepId);
    }
    if (!step) {
      step = userState.circuit.steps.find(s => s.status === 'in_progress' && s.exercise !== 'rest');
    }
    if (!step) {
      step = userState.circuit.steps.find(s => s.status !== 'completed' && s.exercise !== 'rest');
    }
  }

  activeCircuitStep = step;
  activeEvent = null;

  const validEx = (step && step.exercise) ? step.exercise : ((ex === 'pushup') ? 'pushup' : 'squat');
  switchStudioExercise(validEx);

  if (step) {
    configureStudioForStep(step);
  }

  switchView('studio');
  if (!webcamStream) {
    toggleStudioWebcam();
  }
}

function configureStudioForStep(step) {
  if (!step) return;
  const circuit = (userState && userState.circuit) ? userState.circuit : null;
  const steps = (circuit && circuit.steps) ? circuit.steps : [];
  const idx = steps.findIndex(s => s.id === step.id);
  const total = steps.length || 4;

  const stepEl = document.getElementById('studio-exercise-step');
  const nameEl = document.getElementById('studio-exercise-name');
  const criteriaEl = document.getElementById('studio-exercise-criteria');
  const targetLabel = document.getElementById('studio-target-label');
  const targetSlash = document.getElementById('studio-rep-target-slash');

  if (stepEl) stepEl.innerText = `BƯỚC ${idx >= 0 ? idx + 1 : 1}/${total}`;
  if (nameEl) nameEl.innerText = step.title || step.exercise.toUpperCase();
  if (criteriaEl) {
    criteriaEl.innerText = (step.exercise === 'squat') ? 'Hông ngang hoặc thấp hơn gối' : 'Trục plank ≥ 145°';
  }
  if (targetLabel) targetLabel.innerText = `MỤC TIÊU: ${step.target} REPS`;
  if (targetSlash) targetSlash.innerText = `/ ${step.target}`;

  // Next up preview Card 3
  const nextStep = (idx >= 0 && idx + 1 < steps.length) ? steps[idx + 1] : null;
  const upStage = document.getElementById('studio-upcoming-stage');
  const upIcon = document.getElementById('studio-upcoming-icon');
  const upTitle = document.getElementById('studio-upcoming-title');
  const upSub = document.getElementById('studio-upcoming-sub');

  if (nextStep) {
    if (upStage) upStage.innerText = `BƯỚC ${idx + 2}/${total}`;
    if (upIcon) upIcon.innerText = nextStep.exercise === 'rest' ? 'timer' : (nextStep.exercise === 'pushup' ? 'fitness_center' : 'sports_gymnastics');
    if (upTitle) upTitle.innerText = nextStep.title || `${nextStep.target}x ${nextStep.exercise}`;
    if (upSub) upSub.innerText = nextStep.exercise === 'rest' ? `${nextStep.duration_sec || 60}s Nghỉ ngơi & bù nước` : `Mục tiêu: ${nextStep.target} reps`;
  } else {
    if (upStage) upStage.innerText = 'HOÀN TẤT';
    if (upIcon) upIcon.innerText = 'military_tech';
    if (upTitle) upTitle.innerText = 'Về Đích Buổi Tập Hôm Nay!';
    if (upSub) upSub.innerText = 'Chốt điểm nhận thưởng ELO & XP!';
  }

  updateSegmentedBar(0, step.target);
}

function configureStudioForEvent(ev) {
  if (!ev) return;
  const stepEl = document.getElementById('studio-exercise-step');
  const nameEl = document.getElementById('studio-exercise-name');
  const criteriaEl = document.getElementById('studio-exercise-criteria');
  const targetLabel = document.getElementById('studio-target-label');
  const targetSlash = document.getElementById('studio-rep-target-slash');

  const evTarget = ev.target_reps || 100;
  const evDone = ev.progress_reps || 0;
  const sessionTarget = Math.min(25, Math.max(5, evTarget - evDone));

  if (stepEl) stepEl.innerHTML = `<img src="/static/icons/trophy.svg" class="w-4 h-4 inline-block mr-1 align-text-bottom" alt="event" />SỰ KIỆN: ${ev.title}`;
  if (nameEl) nameEl.innerText = `${ev.exercise === 'squat' ? 'Squat' : 'Push-up'} Thi Đấu`;
  if (criteriaEl) criteriaEl.innerText = `Đã đạt: ${evDone}/${evTarget} reps (${ev.percent || 0}%)`;
  if (targetLabel) targetLabel.innerText = `CHỈ TIÊU HIỆP: ${sessionTarget} REPS`;
  if (targetSlash) targetSlash.innerText = `/ ${sessionTarget}`;

  const upStage = document.getElementById('studio-upcoming-stage');
  const upIcon = document.getElementById('studio-upcoming-icon');
  const upTitle = document.getElementById('studio-upcoming-title');
  const upSub = document.getElementById('studio-upcoming-sub');

  if (upStage) upStage.innerText = 'PHẦN THƯỞNG';
  if (upIcon) upIcon.innerHTML = '<img src="/static/icons/trophy.svg" class="w-4 h-4 object-contain" alt="reward"/>';
  if (upTitle) upTitle.innerText = `+${ev.reward_elo} ELO & +${ev.reward_xp || 500} XP`;
  if (upSub) upSub.innerText = `Cần thêm ${Math.max(0, evTarget - evDone)} reps để chạm mốc!`;

  updateSegmentedBar(0, sessionTarget);
}

function getStudioTargetReps() {
  if (activeCircuitStep && activeCircuitStep.target) {
    return activeCircuitStep.target;
  }
  if (activeEvent) {
    const evTarget = activeEvent.target_reps || 100;
    const evDone = activeEvent.progress_reps || 0;
    return Math.min(25, Math.max(5, evTarget - evDone));
  }
  return (currentExercise === 'squat') ? 15 : 12;
}

/* =========================================================================
 * 3.1.1 TRAINING PLANS & ROADMAP CONTROLLER
 * ========================================================================= */

function openTrainingPlansModal() {
  const modal = document.getElementById('modal-training-plans');
  if (!modal) return;
  modal.classList.remove('hidden');
  renderPlansModalContent();
}

function closeTrainingPlansModal() {
  const modal = document.getElementById('modal-training-plans');
  if (modal) modal.classList.add('hidden');
}

function renderPlansModalContent() {
  if (!userState) return;

  // 1. Curricula grid
  const trackGrid = document.getElementById('plans-track-grid');
  const available = userState.available_plans || [];
  const currentGoal = (userState.user && userState.user.fitness_goal) ? userState.user.fitness_goal : 'strength';

  if (trackGrid && available.length) {
    trackGrid.innerHTML = available.map(p => {
      const isActive = p.id === currentGoal;
      return `
        <div onclick="selectCurriculumPlan('${p.id}')" class="p-3.5 rounded-xl transition-all cursor-pointer border flex flex-col justify-between gap-2.5 ${
          isActive 
            ? 'bg-primary-container/15 border-primary-container shadow-[0_0_15px_rgba(16,185,129,0.2)]' 
            : 'bg-surface-container hover:bg-surface-container-high border-outline-variant/20'
        }">
          <div class="flex items-center justify-between">
            <div class="w-9 h-9 rounded-lg ${isActive ? 'bg-primary-container text-on-primary' : 'bg-surface-container-high text-primary-container'} flex items-center justify-center">
              <span class="material-symbols-outlined text-[20px]">${p.icon || 'fitness_center'}</span>
            </div>
            ${isActive ? '<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-primary-container text-on-primary">ĐANG TẬP</span>' : ''}
          </div>
          <div>
            <h5 class="font-label-md font-bold text-on-surface text-sm leading-snug">${p.name}</h5>
            <p class="font-body-sm text-[11px] text-on-surface-variant line-clamp-2 mt-0.5 leading-relaxed">${p.description}</p>
          </div>
          <div class="pt-1 border-t border-outline-variant/15 flex items-center justify-between text-[11px] font-semibold text-primary-container">
            <span>7 Ngày Rèn Luyện</span>
            <span>${isActive ? 'Đang Chọn' : 'Chọn Lộ Trình →'}</span>
          </div>
        </div>
      `;
    }).join('');
  }

  // 2. 7-Day progression
  const daysContainer = document.getElementById('plans-days-container');
  const activePlan = userState.active_plan;
  const roadmapTitle = document.getElementById('plans-roadmap-title');
  const currentDayBadge = document.getElementById('plans-current-day-badge');

  if (activePlan) {
    if (roadmapTitle) roadmapTitle.innerText = `Tiến Trình 7 Ngày: ${activePlan.name}`;
    if (currentDayBadge) currentDayBadge.innerText = `Hôm nay: Ngày ${String(activePlan.current_day).padStart(2, '0')}/${activePlan.total_days}`;

    if (daysContainer && activePlan.days) {
      daysContainer.innerHTML = activePlan.days.map(d => {
        const isCurrent = d.is_current;
        const isCompleted = d.is_completed;

        return `
          <div onclick="selectPlanDay(${d.day})" class="p-2.5 rounded-xl border flex flex-col justify-between gap-1.5 transition-all cursor-pointer ${
            isCurrent
              ? 'bg-primary-container/20 border-primary-container shadow-md'
              : isCompleted
              ? 'bg-surface-container/90 border-tertiary-container/30'
              : 'bg-surface-container-low hover:bg-surface-container border-outline-variant/20'
          }">
            <div class="flex items-center justify-between">
              <span class="font-mono text-[10px] font-bold ${isCurrent ? 'text-primary-container' : 'text-on-surface-variant'}">NGÀY ${String(d.day).padStart(2, '0')}</span>
              ${isCompleted ? '<span class="material-symbols-outlined text-xs text-tertiary-container">check_circle</span>' : isCurrent ? '<span class="w-2 h-2 rounded-full bg-primary-container animate-pulse"></span>' : '<span class="material-symbols-outlined text-xs text-outline">timer</span>'}
            </div>
            <div class="font-label-sm font-bold text-xs text-on-surface line-clamp-2 leading-tight">${d.title}</div>
            <div class="text-[10px] text-on-surface-variant font-mono flex items-center gap-1.5"><span class="inline-flex items-center gap-0.5"><img src="/static/icons/timer.svg" class="w-3 h-3" alt="time" />${d.total_time_mins || 15}p</span> • <span class="inline-flex items-center gap-0.5"><img src="/static/icons/bolt.svg" class="w-3 h-3" alt="xp" />+${d.xp_bounty || 250}</span></div>
            <button class="w-full py-1 rounded text-[10px] font-bold text-center transition-all ${
              isCurrent
                ? 'bg-primary-container text-on-primary'
                : 'bg-surface-container-high hover:bg-surface-bright text-on-surface-variant'
            }">
              ${isCurrent ? 'Tập Hôm Nay' : isCompleted ? 'Xem Lại' : 'Chọn Ngày'}
            </button>
          </div>
        `;
      }).join('');
    }
  }
}

async function selectCurriculumPlan(planId) {
  try {
    const uid = currentUser ? currentUser.id : null;
    const res = await fetch('/api/plans/select', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: uid, plan_id: planId })
    });
    const data = await res.json();
    if (data.success && data.user_state) {
      userState = data.user_state;
      renderUserState(userState);
      renderPlansModalContent();
      showNotificationToast('Đã chuyển sang lộ trình mới thành công!', 'success');
    }
  } catch (err) {
    showNotificationToast('Lỗi khi chuyển giáo án: ' + err.message, 'error');
  }
}

async function selectPlanDay(dayNum) {
  try {
    const uid = currentUser ? currentUser.id : null;
    const res = await fetch('/api/plans/select-day', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: uid, day: dayNum })
    });
    const data = await res.json();
    if (data.success && data.user_state) {
      userState = data.user_state;
      renderUserState(userState);
      renderPlansModalContent();
      closeTrainingPlansModal();
      showNotificationToast(`Đã thiết lập bài tập Ngày ${dayNum} cho hôm nay!`, 'success');
    }
  } catch (err) {
    showNotificationToast('Lỗi khi chọn ngày: ' + err.message, 'error');
  }
}

/* =========================================================================
 * 3.2 REAL-TIME MONTHLY ACTIVITY HEATMAP (3-COLOR TIERS)
 * ========================================================================= */

async function fetchAndRenderMonthlyHeatmap(year, month) {
  const container = document.getElementById('heatmap-calendar-grid');
  const labelEl = document.getElementById('heatmap-month-label');
  if (!container) return;

  if (labelEl) {
    labelEl.innerText = `${String(month).padStart(2, '0')}/${year}`;
  }

  // Update Weekday headers according to current language
  const weekdaysEl = document.getElementById('heatmap-weekday-labels');
  if (weekdaysEl) {
    const lang = (typeof currentLang !== 'undefined') ? currentLang : 'vi';
    const daysMap = {
      vi: ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'],
      en: ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su'],
      zh: ['一', '二', '三', '四', '五', '六', '日'],
      ja: ['月', '火', '水', '木', '金', '土', '日']
    };
    const days = daysMap[lang] || daysMap.en;
    weekdaysEl.innerHTML = days.map(d => `<span>${d}</span>`).join('');
  }

  let activity = {};
  try {
    const uid = currentUser ? currentUser.id : null;
    const email = currentUser ? currentUser.email : null;
    const url = `/api/user/monthly-activity?user_id=${uid || ''}&email=${encodeURIComponent(email || '')}&year=${year}&month=${month}`;
    const res = await fetch(url);
    if (res.ok) {
      const data = await res.json();
      if (data.success && data.activity) {
        activity = data.activity;
      }
    }
  } catch (err) {
    console.warn("Failed to fetch monthly activity:", err);
  }

  // Days in month
  const numDays = new Date(year, month, 0).getDate();
  // Monday-based offset (0: Mon, 6: Sun)
  const firstDay = new Date(year, month - 1, 1).getDay();
  const offset = (firstDay + 6) % 7;

  let html = '';

  // Blank filler cells before 1st of month
  for (let i = 0; i < offset; i++) {
    html += `<div class="aspect-square rounded-md bg-[var(--panel-2)]/30 border border-[var(--line)]/20 opacity-20 pointer-events-none"></div>`;
  }

  // Cells for each day in month
  for (let d = 1; d <= numDays; d++) {
    const dateStr = `${year}-${String(month).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
    const dayData = activity[dateStr];
    const reps = (typeof dayData === 'object' && dayData !== null) ? (dayData.reps || 0) : (Number(dayData) || 0);
    const sessions = (typeof dayData === 'object' && dayData !== null) ? (dayData.sessions || 1) : 1;
    const avgForm = (typeof dayData === 'object' && dayData !== null && dayData.avg_form) ? `${dayData.avg_form}%` : '';

    let tierClass = '';
    let repsPill = '';
    let tooltip = reps > 0
      ? `${dateStr}: ${reps} reps (${sessions} buổi${avgForm ? ', chuẩn form ' + avgForm : ''})`
      : `${dateStr}: Không tập (0 reps)`;

    if (reps === 0) {
      // Tier 1: Không tập (0)
      tierClass = 'bg-[var(--panel-2)] border border-[var(--line)] text-[var(--muted)] hover:border-[var(--muted)]/50';
    } else if (reps < 50) {
      // Tier 2: Có tập (1 - 49)
      tierClass = 'bg-emerald-500/20 border border-emerald-500/40 text-emerald-400 font-bold hover:bg-emerald-500/30 shadow-sm';
      repsPill = `<span class="text-[9px] font-extrabold text-emerald-400 block leading-none mt-0.5">${reps}</span>`;
    } else {
      // Tier 3: 50+ (Tập nhiều)
      tierClass = 'bg-[var(--lime)] border border-[var(--lime)] text-[#0c140e] font-black hover:brightness-105 shadow-[0_0_12px_rgba(183,245,43,0.35)]';
      repsPill = `<span class="text-[9px] font-black text-[#0c140e] block leading-none mt-0.5">${reps}+</span>`;
    }

    html += `
      <div title="${tooltip}" class="aspect-square rounded-md p-0.5 sm:p-1 flex flex-col items-center justify-center transition-all cursor-pointer ${tierClass}">
        <span class="text-[11px] leading-none">${d}</span>
        ${repsPill}
      </div>
    `;
  }

  container.innerHTML = html;
}

function changeHeatmapMonth(delta) {
  heatmapMonth += delta;
  if (heatmapMonth > 12) {
    heatmapMonth = 1;
    heatmapYear += 1;
  } else if (heatmapMonth < 1) {
    heatmapMonth = 12;
    heatmapYear -= 1;
  }
  fetchAndRenderMonthlyHeatmap(heatmapYear, heatmapMonth);
}

function prevHeatmapMonth() {
  changeHeatmapMonth(-1);
}

function nextHeatmapMonth() {
  changeHeatmapMonth(1);
}

window.changeHeatmapMonth = changeHeatmapMonth;
window.prevHeatmapMonth = prevHeatmapMonth;
window.nextHeatmapMonth = nextHeatmapMonth;

/* =========================================================================
 * 3.3 REAL-TIME PERSONAL RECORD DUEL (GHOST ARENA) DATA
 * ========================================================================= */

async function loadGhostArenaData() {
  const tbody = document.getElementById('ghost-matchups-tbody');
  if (!tbody) return;

  let workouts = [];
  try {
    const uid = currentUser ? currentUser.id : null;
    const email = currentUser ? currentUser.email : null;
    const url = `/api/user/workout-history?user_id=${uid || ''}&email=${encodeURIComponent(email || '')}&limit=10`;
    const res = await fetch(url);
    if (res.ok) {
      const data = await res.json();
      if (data.success && data.workouts) {
        workouts = data.workouts;
      }
    }
  } catch (err) {
    console.warn("Failed to load workout history for ghost arena:", err);
  }

  if (!workouts.length) {
    tbody.innerHTML = `
      <tr>
        <td colspan="7" class="py-8 text-center text-on-surface-variant font-label-md">
          Chưa có dữ liệu phiên đấu. Hãy hoàn thành bài tập đầu tiên trong Studio để xác lập kỷ lục!
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = workouts.map(w => {
    const dt = w.created_at ? w.created_at.substring(0, 16) : 'Gần đây';
    const exName = (w.exercise || 'squat').toUpperCase();
    const ghostReps = Math.max(0, (w.reps || 10) - 2);
    const yourReps = w.reps || 0;
    const formAcc = w.form_score ? `${Math.round(w.form_score)}%` : '92%';
    const outcome = yourReps >= ghostReps
      ? `<span class="px-2 py-0.5 rounded bg-tertiary-container/20 text-tertiary font-bold text-xs inline-flex items-center gap-1">Vượt Kỷ Lục <img src="/static/icons/trophy.svg" class="w-3.5 h-3.5 inline-block" alt="trophy" /></span>`
      : `<span class="px-2 py-0.5 rounded bg-surface-container-high text-on-surface-variant text-xs">Ghi Nhận</span>`;

    return `
      <tr class="hover:bg-surface-container/50 transition-colors">
        <td class="py-3 px-3 font-mono text-xs text-on-surface-variant">${dt}</td>
        <td class="py-3 px-3 font-semibold text-on-surface">${exName}</td>
        <td class="py-3 px-3 text-on-surface-variant">${ghostReps} reps</td>
        <td class="py-3 px-3 font-bold text-tertiary-container">${yourReps} reps</td>
        <td class="py-3 px-3">${formAcc}</td>
        <td class="py-3 px-3">${outcome}</td>
        <td class="py-3 px-3 text-right font-bold text-primary-container">+35 ELO</td>
      </tr>
    `;
  }).join('');
}

/* =========================================================================
 * 3.4 AI BIOMETRIC ONBOARDING & CUSTOM ROUTINE GENERATOR (GROQ API)
 * ========================================================================= */

function openAiOnboardingModal() {
  const modal = document.getElementById('modal-ai-onboarding');
  if (!modal) return;
  modal.classList.remove('hidden');

  const btnSubmit = document.getElementById('btn-submit-ai-onboard');
  const loading = document.getElementById('onboard-loading');
  const resultCard = document.getElementById('onboard-result-card');
  if (resultCard) resultCard.classList.add('hidden');
  if (loading) loading.classList.add('hidden');
  if (btnSubmit) btnSubmit.classList.remove('hidden');

  // Pre-populate if user has values
  const u = (userState && userState.user) ? userState.user : currentUser;
  if (u) {
    if (u.age) document.getElementById('onboard-age').value = u.age;
    if (u.gender) document.getElementById('onboard-gender').value = u.gender;
    if (u.height_cm) document.getElementById('onboard-height').value = u.height_cm;
    if (u.weight_kg) document.getElementById('onboard-weight').value = u.weight_kg;
    if (u.days_per_week) document.getElementById('onboard-days').value = u.days_per_week;
    if (u.fitness_goal) document.getElementById('onboard-goal').value = u.fitness_goal;
  }
}

function closeAiOnboardingModal() {
  const modal = document.getElementById('modal-ai-onboarding');
  if (modal) modal.classList.add('hidden');
}

function reanalyzeAiOnboarding() {
  const btnSubmit = document.getElementById('btn-submit-ai-onboard');
  const loading = document.getElementById('onboard-loading');
  const resultCard = document.getElementById('onboard-result-card');
  if (resultCard) resultCard.classList.add('hidden');
  if (loading) loading.classList.add('hidden');
  if (btnSubmit) {
    btnSubmit.classList.remove('hidden');
    btnSubmit.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
  const ageInput = document.getElementById('onboard-age');
  if (ageInput) ageInput.focus();
}

async function submitAiOnboarding() {
  const age = parseInt(document.getElementById('onboard-age').value) || 24;
  const gender = document.getElementById('onboard-gender').value || 'male';
  const height_cm = parseFloat(document.getElementById('onboard-height').value) || 172;
  const weight_kg = parseFloat(document.getElementById('onboard-weight').value) || 65;
  const days_per_week = parseInt(document.getElementById('onboard-days').value) || 4;
  const fitness_goal = document.getElementById('onboard-goal').value || 'strength';

  const btnSubmit = document.getElementById('btn-submit-ai-onboard');
  const loading = document.getElementById('onboard-loading');
  const resultCard = document.getElementById('onboard-result-card');

  if (btnSubmit) btnSubmit.classList.add('hidden');
  if (loading) loading.classList.remove('hidden');
  if (resultCard) resultCard.classList.add('hidden');

  let hasError = false;

  try {
    const uid = currentUser ? currentUser.id : null;
    const email = currentUser ? currentUser.email : null;
    const lang = (typeof currentLang !== 'undefined') ? currentLang : 'vi';

    const res = await fetch('/api/ai/generate-assessment', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: uid,
        email: email,
        age: age,
        height_cm: height_cm,
        weight_kg: weight_kg,
        gender: gender,
        days_per_week: days_per_week,
        fitness_goal: fitness_goal,
        lang: lang
      })
    });

    const data = await res.json();
    if (!res.ok || !data.success) {
      hasError = true;
      showNotificationToast('Lỗi phân tích AI: ' + (data.error || 'Vui lòng thử lại sau'), 'error');
      return;
    }

    const plan = data.plan;
    if (resultCard && plan) {
      resultCard.classList.remove('hidden');
      const bmiEl = document.getElementById('onboard-result-bmi');
      const assessEl = document.getElementById('onboard-result-assessment');
      const recsEl = document.getElementById('onboard-result-recs');

      if (bmiEl && plan.bmi) bmiEl.innerText = `BMI ${plan.bmi} • ${plan.bmi_category || ''}`;
      if (assessEl && plan.assessment) assessEl.innerText = plan.assessment;
      if (recsEl && plan.recommendations) {
        recsEl.innerHTML = plan.recommendations.map(r => `<li>${r}</li>`).join('');
      }
    }

    if (data.user_state) {
      userState = data.user_state;
      if (data.user_state.user) {
        currentUser = { ...currentUser, ...data.user_state.user };
        localStorage.setItem('streakfit_user', JSON.stringify(currentUser));
      }
      renderUserState(userState);
      if (userState.circuit) {
        renderCircuitSteps(userState.circuit);
      }
    }

    showNotificationToast(t('onboard_plan_created_success') || 'Đã phân tích thể trạng BMI thành công!', 'success');

    if (resultCard) {
      resultCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }

    // Modal stays open so the user can review results at their own pace.
  } catch (err) {
    hasError = true;
    showNotificationToast('Lỗi kết nối Groq AI: ' + err.message, 'error');
  } finally {
    if (loading) loading.classList.add('hidden');
    if (hasError && btnSubmit) {
      btnSubmit.classList.remove('hidden');
    }
  }
}

window.openAiOnboardingModal = openAiOnboardingModal;
window.closeAiOnboardingModal = closeAiOnboardingModal;
window.reanalyzeAiOnboarding = reanalyzeAiOnboarding;
window.submitAiOnboarding = submitAiOnboarding;

async function handleAlertToggleChange(e) {
  const isEnabled = e.target.checked;
  try {
    const uid = currentUser ? currentUser.id : null;
    await fetch('/api/toggle-alert', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled: isEnabled, user_id: uid })
    });
    showNotificationToast(`Danger Alert ${isEnabled ? 'Armed (8:00 PM)' : 'Disarmed'}`, 'info');
  } catch (err) {
    console.error("Failed to update danger alert:", err);
  }
}

function calcWorkoutEloGain(validReps, invalidReps, exercise) {
  const reps = parseInt(validReps) || 0;
  const invalids = parseInt(invalidReps) || 0;
  if (reps <= 0) return 0;

  const target = getStudioTargetReps();
  const totalAttempts = reps + invalids;
  const accuracy = totalAttempts > 0 ? (reps / totalAttempts) : 0.95;

  // Base participation points
  const base = 8;
  // Rep reward scaled by form accuracy
  const repPoints = Math.round(reps * 1.6 * accuracy);
  // Target completion bonus
  const targetBonus = (reps >= target) ? 10 : 0;

  // Total bounded between 10 and 50 ELO
  return Math.min(50, Math.max(10, base + repPoints + targetBonus));
}

let pendingWorkoutSession = null;

function promptEndWorkoutModal() {
  const uid = currentUser ? currentUser.id : null;
  const engineSummary = (window.streakFitEngine && typeof window.streakFitEngine.getSessionSummary === 'function')
    ? window.streakFitEngine.getSessionSummary()
    : null;
  const reps = engineSummary ? engineSummary.reps : (prevRepsCount || 0);
  const invalidReps = engineSummary ? engineSummary.invalidReps : (prevInvalidCount || 0);
  const exercise = currentExercise || 'squat';
  const target = getStudioTargetReps();

  const totalAttempts = reps + invalidReps;
  const formScore = (engineSummary && totalAttempts > 0)
    ? Math.round(engineSummary.formScore)
    : (totalAttempts > 0 ? Math.round((reps / totalAttempts) * 100) : (reps > 0 ? 95 : 0));
  const calories = (engineSummary && engineSummary.calories !== undefined)
    ? engineSummary.calories
    : Math.round(reps * (exercise === 'squat' ? 0.35 : 0.42) * 10) / 10;
  const eloGain = calcWorkoutEloGain(reps, invalidReps, exercise);

  pendingWorkoutSession = {
    elo_gain: eloGain,
    user_id: uid,
    exercise: exercise,
    reps: reps,
    invalid_reps: invalidReps,
    form_score: formScore,
    calories: calories,
    circuit_step_id: activeCircuitStep ? activeCircuitStep.id : null,
    event_id: activeEvent ? activeEvent.id : null
  };

  const modal = document.getElementById('modal-workout-summary');
  if (!modal) {
    endWorkoutAndLogEloDirect();
    return;
  }

  const titleEl = document.getElementById('summary-workout-title');
  const validRepsEl = document.getElementById('summary-valid-reps');
  const targetRepsEl = document.getElementById('summary-target-reps');
  const invalidRepsEl = document.getElementById('summary-invalid-reps');
  const formScoreEl = document.getElementById('summary-form-score');
  const formStatusEl = document.getElementById('summary-form-status');
  const caloriesEl = document.getElementById('summary-calories');
  const exerciseNameEl = document.getElementById('summary-exercise-name');
  const eloGainEl = document.getElementById('summary-elo-gain');
  const eloFormulaEl = document.getElementById('summary-elo-formula');
  const feedbackDetailEl = document.getElementById('summary-feedback-detail');

  if (titleEl) {
    titleEl.innerText = exercise === 'squat' ? 'Squat (Gập Gối Sinh Cơ Học)' : 'Push-up (Hít Đất Khóa Trục)';
  }
  if (validRepsEl) validRepsEl.innerText = reps;
  if (targetRepsEl) targetRepsEl.innerText = `/ ${target} reps`;
  const unassessedReps = engineSummary?.unassessedReps || 0;
  if (invalidRepsEl) invalidRepsEl.innerText = `${invalidReps} lỗi · ${unassessedReps} chưa chấm`;
  if (formScoreEl) formScoreEl.innerText = totalAttempts ? `${formScore}%` : '—';
  if (formStatusEl) {
    if (!totalAttempts) {
      formStatusEl.innerText = 'Chưa có rep được chấm';
      formStatusEl.className = 'text-[11px] text-[var(--muted)] mt-0.5';
    } else if (formScore >= 90) {
      formStatusEl.innerText = 'Điểm kỹ thuật cao';
      formStatusEl.className = 'text-[11px] text-primary font-bold mt-0.5';
    } else if (formScore >= 75) {
      formStatusEl.innerText = 'Đạt Chuẩn Luyện Tập';
      formStatusEl.className = 'text-[11px] text-tertiary font-bold mt-0.5';
    } else {
      formStatusEl.innerText = 'Cần Điều Chỉnh Biên Độ';
      formStatusEl.className = 'text-[11px] text-error font-bold mt-0.5';
    }
  }
  if (caloriesEl) caloriesEl.innerText = calories;
  if (exerciseNameEl) exerciseNameEl.innerText = exercise.toUpperCase();
  if (eloGainEl) eloGainEl.innerText = `+${eloGain}`;
  if (eloFormulaEl) {
    if (reps === 0) {
      eloFormulaEl.innerText = 'Chưa hoàn thành reps nào';
    } else {
      const repPts = Math.round(reps * 1.6 * (formScore / 100));
      const bonus = reps >= target ? ' + Thưởng Vượt Đích 10' : '';
      eloFormulaEl.innerText = `Base 8 + Reps (${repPts})${bonus}`;
    }
  }
  if (feedbackDetailEl) {
    if (!totalAttempts && unassessedReps) {
      feedbackDetailEl.innerText = 'Camera đã ghi nhận chu kỳ nhưng thiếu điểm khớp để chấm. Hãy lùi lại và ưu tiên góc ngang.';
    } else if (reps === 0) {
      feedbackDetailEl.innerText = 'Hệ thống chưa ghi nhận rep hợp lệ nào trong buổi tập này. Hãy mở camera và thực hiện đúng biên độ góc khớp để tích lũy ELO!';
    } else if (formScore >= 90) {
      feedbackDetailEl.innerText = 'Kỹ thuật xuất sắc! Trục cột sống và góc gập khớp hoàn toàn chuẩn xác. Độ ổn định tư thế đạt mức thi đấu chuyên nghiệp.';
    } else {
      feedbackDetailEl.innerText = 'Buổi tập ghi nhận nỗ lực tốt! Chú ý giữ vững nhịp thở và không để võng lưng hoặc gập gối quá nông ở những reps cuối.';
    }
  }

  modal.classList.remove('hidden');
}

function closeWorkoutSummaryModal(stayInStudio = false) {
  const modal = document.getElementById('modal-workout-summary');
  if (modal) modal.classList.add('hidden');
}

async function confirmEndWorkoutAndSave() {
  if (!pendingWorkoutSession) {
    const reps = prevRepsCount || 0;
    const invalidReps = prevInvalidCount || 0;
    const totalAttempts = reps + invalidReps;
    const formScore = totalAttempts > 0 ? Math.min(100, Math.round((reps / totalAttempts) * 100)) : (reps > 0 ? 96 : 0);
    const eloGain = calcWorkoutEloGain(reps, invalidReps, currentExercise);
    pendingWorkoutSession = {
      user_id: currentUser ? currentUser.id : null,
      exercise: currentExercise,
      reps: reps,
      invalid_reps: invalidReps,
      elo_gain: eloGain,
      form_score: formScore,
      duration_sec: workoutSeconds || 0,
      circuit_step: activeCircuitStep ? activeCircuitStep.step_index : null,
      event_id: activeEvent ? activeEvent.id : null,
      already_logged_reps: wsSyncedRepsCount
    };
  }
  if (pendingWorkoutSession && pendingWorkoutSession.already_logged_reps === undefined) {
    pendingWorkoutSession.already_logged_reps = wsSyncedRepsCount;
  }
  try {
    const res = await fetch('/api/end-workout', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(pendingWorkoutSession)
    });
    const data = await res.json();
    if (data.success && data.user_state) {
      renderUserState(data.user_state);
      showNotificationToast(`Ghi nhận thành công +${pendingWorkoutSession.elo_gain} ELO!`, 'success');
      
      if (data.circuit_completed) {
        showNotificationToast(`Chúc mừng! Bạn đã hoàn thành toàn bộ Giáo án Ngày ${data.day || ''}! +100 XP Thưởng!`, 'success');
      }
      if (data.completed_events && data.completed_events.length > 0) {
        data.completed_events.forEach(ev => {
          showNotificationToast(`Hoàn thành sự kiện: ${ev.title}! Nhận thưởng huy hiệu & ELO!`, 'success');
        });
      }

      // Reset studio context
      activeCircuitStep = null;
      activeEvent = null;
      pendingWorkoutSession = null;

      closeWorkoutSummaryModal(false);
      
      if (webcamStream) {
        toggleStudioWebcam();
      }
      setTimeout(() => {
        switchView('dashboard');
      }, 300);
    } else {
      showNotificationToast('Không thể lưu buổi tập. Vui lòng thử lại.', 'error');
    }
  } catch (err) {
    console.error("Error saving workout session:", err);
    showNotificationToast("Lỗi kết nối khi lưu buổi tập: " + err.message, 'error');
  }
}

window.promptEndWorkoutModal = promptEndWorkoutModal;
window.closeWorkoutSummaryModal = closeWorkoutSummaryModal;
window.confirmEndWorkoutAndSave = confirmEndWorkoutAndSave;

// Backwards-compatible caller
function endWorkoutAndLogElo() {
  promptEndWorkoutModal();
}

async function endWorkoutAndLogEloDirect() {
  await confirmEndWorkoutAndSave();
}

function pauseStudioRoutine() {
  if (isStreaming) {
    isStreaming = false;
    showNotificationToast(t('pause_routine'), 'info');
  } else {
    isStreaming = true;
    showNotificationToast(t('voice_active'), 'info');
  }
}

function skipStudioExercise() {
  const nextEx = currentExercise === 'squat' ? 'pushup' : 'squat';
  switchStudioExercise(nextEx);
  showNotificationToast(`${t('exercise_skipped_msg')} ${nextEx.toUpperCase()}`, 'info');
}

/* =========================================================================
 * 4. SETTINGS & SHIELD TERMINAL
 * ========================================================================= */

function loadSettingsFields() {
  if (!userState || !userState.user) return;
  const u = userState.user;

  const nameInput = document.getElementById('settings-input-name');
  const callsignInput = document.getElementById('settings-input-callsign');
  const emailInput = document.getElementById('settings-input-email');
  const displayName = document.getElementById('settings-display-name');
  const displayTier = document.getElementById('settings-display-tier');
  const avatarText = document.getElementById('settings-avatar-text');

  if (nameInput) nameInput.value = u.name || '';
  if (callsignInput) callsignInput.value = u.callsign || 'AM';
  if (emailInput) emailInput.value = u.email || '';
  if (displayName) displayName.innerText = u.name || 'Alex Minh';
  if (displayTier) displayTier.innerText = `${u.elo} ELO · ${u.tier}`;
  
  const userAvatar = u.avatar || u.callsign || 'AM';
  if (avatarText) avatarText.innerHTML = getAvatarHTML(userAvatar, 'w-12 h-12 object-contain', 'AM');
  const avatarInput = document.getElementById('settings-avatar-input');
  if (avatarInput) avatarInput.value = userAvatar;

  // Alert settings
  const alertTimeSelect = document.getElementById('settings-alert-time');
  const alertToggle = document.getElementById('settings-alert-toggle');
  const dailyTargetInput = document.getElementById('settings-daily-target');
  if (alertTimeSelect && u.alert_time) alertTimeSelect.value = u.alert_time;
  if (alertToggle && u.alert_enabled !== undefined) alertToggle.checked = Boolean(u.alert_enabled);
  if (dailyTargetInput && u.daily_objective) dailyTargetInput.value = u.daily_objective;

  // Voice settings
  const voiceToggle = document.getElementById('settings-voice-toggle');
  const voiceLangSelect = document.getElementById('settings-voice-lang');
  if (voiceToggle && u.voice_enabled !== undefined) voiceToggle.checked = Boolean(u.voice_enabled);
  if (voiceLangSelect) voiceLangSelect.value = voiceLanguage;

  selectSettingsFocus(u.primary_focus || 'strength');
  loadSmtpSettings();
}

function selectAvatarPreset(val) {
  const inp = document.getElementById('settings-avatar-input');
  if (inp) inp.value = val;
  updateAvatarPreview(val);
}

function updateAvatarPreview(val) {
  const txt = document.getElementById('settings-avatar-text');
  if (txt) {
    const fallback = currentUser ? (currentUser.callsign || 'M') : 'M';
    txt.innerHTML = getAvatarHTML(val ? val.trim() : fallback, 'w-12 h-12 object-contain', fallback);
  }
}

function resetAvatarToCallsign() {
  const val = currentUser ? (currentUser.callsign || (currentUser.name ? currentUser.name.charAt(0).toUpperCase() : 'M')) : 'M';
  selectAvatarPreset(val);
}

window.selectAvatarPreset = selectAvatarPreset;
window.updateAvatarPreview = updateAvatarPreview;
window.resetAvatarToCallsign = resetAvatarToCallsign;

async function handleAvatarFileUpload(event) {
  const file = event.target.files && event.target.files[0];
  if (!file) return;

  if (!file.type.startsWith('image/')) {
    showNotificationToast(t('invalid_image_type') || "Vui lòng chọn tệp hình ảnh hợp lệ (PNG, JPG, WebP)!", "warning");
    return;
  }

  const reader = new FileReader();
  reader.onload = function(e) {
    const img = new Image();
    img.onload = async function() {
      // Create high-res 160x160 canvas for avatar thumbnail
      const canvas = document.createElement('canvas');
      const size = 160;
      canvas.width = size;
      canvas.height = size;
      const ctx = canvas.getContext('2d');

      // Center crop square
      const minDim = Math.min(img.width, img.height);
      const sx = (img.width - minDim) / 2;
      const sy = (img.height - minDim) / 2;
      ctx.drawImage(img, sx, sy, minDim, minDim, 0, 0, size, size);

      const dataUrl = canvas.toDataURL('image/webp', 0.88);

      // 1. Update settings input and preview
      const inp = document.getElementById('settings-avatar-input');
      if (inp) inp.value = dataUrl;
      updateAvatarPreview(dataUrl);

      // 2. Update currentUser object & localStorage
      if (currentUser) {
        currentUser.avatar = dataUrl;
        localStorage.setItem('streakfit_user', JSON.stringify(currentUser));

        // 3. Update topbar header avatar
        const headerAvatar = document.getElementById('header-user-avatar-mark');
        if (headerAvatar) {
          headerAvatar.innerHTML = getAvatarHTML(dataUrl, 'w-full h-full object-cover rounded-full', 'M');
        }

        // 4. Update profile modal avatar if open
        const profileModalAvatar = document.getElementById('profile-modal-avatar-text');
        if (profileModalAvatar) {
          profileModalAvatar.innerHTML = getAvatarHTML(dataUrl, 'w-full h-full object-cover rounded-full', 'M');
        }

        // 5. Persist to server database via API
        try {
          const res = await fetch('/api/settings/update-profile', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              user_id: currentUser.id,
              avatar: dataUrl
            })
          });
          const resData = await res.json();
          if (resData.success) {
            showNotificationToast(t('avatar_updated_success') || "Đã cập nhật ảnh đại diện thành công!", "success");
          }
        } catch (netErr) {
          console.warn("Failed to auto-save avatar to server:", netErr);
        }
      }
    };
    img.src = e.target.result;
  };
  reader.readAsDataURL(file);
}

window.handleAvatarFileUpload = handleAvatarFileUpload;

function selectSettingsFocus(focus) {
  settingsSelectedFocus = focus;
  const container = document.getElementById('settings-focus-container');
  if (!container) return;

  const btns = container.querySelectorAll('.settings-focus-btn');
  btns.forEach(b => {
    if (b.innerText.toLowerCase().includes(focus)) {
      b.className = 'settings-focus-btn py-2 px-3 rounded-lg font-label-sm text-on-primary bg-primary-container font-bold text-center transition-all';
    } else {
      b.className = 'settings-focus-btn py-2 px-3 rounded-lg bg-surface-container font-label-sm text-on-surface-variant hover:text-on-surface text-center transition-all';
    }
  });
}

async function saveAllSettings() {
  if (!currentUser) return;
  const name = document.getElementById('settings-input-name').value.trim();
  const callsign = document.getElementById('settings-input-callsign').value.trim();
  const alertEnabled = document.getElementById('settings-alert-toggle').checked;
  const alertTime = document.getElementById('settings-alert-time').value;
  const voiceEnabledVal = document.getElementById('settings-voice-toggle').checked;
  const voiceLangVal = document.getElementById('settings-voice-lang').value;
  const dailyTarget = parseInt(document.getElementById('settings-daily-target').value) || 50;
  
  const avatarInput = document.getElementById('settings-avatar-input');
  const avatarVal = avatarInput ? avatarInput.value.trim() : (currentUser.avatar || callsign || 'M');

  voiceEnabled = voiceEnabledVal;
  voiceLanguage = voiceLangVal;

  try {
    const res = await fetch('/api/settings/update-profile', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: currentUser.id,
        name,
        callsign,
        alert_enabled: alertEnabled,
        alert_time: alertTime,
        primary_focus: settingsSelectedFocus,
        voice_enabled: voiceEnabledVal,
        voice_lang: voiceLangVal,
        avatar: avatarVal
      })
    });

    const data = await res.json();
    if (data.success && data.user) {
      currentUser = data.user;
      localStorage.setItem('streakfit_user', JSON.stringify(currentUser));
      if (data.user_state) renderUserState(data.user_state);
      loadSettingsFields();

      // Instantly refresh topbar avatar
      const headerAvatarMark = document.getElementById('header-user-avatar-mark');
      if (headerAvatarMark) {
        headerAvatarMark.innerHTML = getAvatarHTML(currentUser.avatar || currentUser.callsign, 'w-5 h-5 object-contain', 'M');
      }

      showNotificationToast('Cập nhật hồ sơ & avatar thành công!', 'success');
    }
  } catch (err) {
    showNotificationToast("Lỗi khi lưu cài đặt: " + err.message, "error");
  }
}

window.saveSettings = saveAllSettings;

async function submitChangePassword() {
  if (!currentUser) return;
  const currPass = document.getElementById('settings-curr-pass').value;
  const newPass = document.getElementById('settings-new-pass').value;
  const confPass = document.getElementById('settings-conf-pass').value;

  if (!currPass || !newPass) {
    showNotificationToast("Please enter current and new passkeys.", "error");
    return;
  }
  if (newPass !== confPass) {
    showNotificationToast("New passkeys do not match.", "error");
    return;
  }

  try {
    const res = await fetch('/api/settings/change-password', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: currentUser.id,
        current_password: currPass,
        new_password: newPass
      })
    });

    const data = await res.json();
    if (!res.ok || !data.success) {
      showNotificationToast(data.error || "Password change failed.", "error");
      return;
    }

    showNotificationToast("Passkey successfully updated!", "success");
    document.getElementById('settings-curr-pass').value = '';
    document.getElementById('settings-new-pass').value = '';
    document.getElementById('settings-conf-pass').value = '';

  } catch (err) {
    showNotificationToast("Passkey change error: " + err.message, "error");
  }
}

// --- REAL SMTP EMAIL CONFIGURATION ---
function toggleSmtpGuide() {
  const guide = document.getElementById('smtp-guide-box');
  if (guide) {
    guide.classList.toggle('hidden');
  }
}

async function loadSmtpSettings() {
  const isAdmin = currentUser && Boolean(currentUser.is_admin || (currentUser.email && currentUser.email.toLowerCase().includes('admin')) || currentUser.role === 'admin' || currentUser.name === 'Administrator');
  if (!isAdmin) return;

  try {
    const uid = currentUser ? currentUser.id : null;
    const email = currentUser ? currentUser.email : null;
    const res = await fetch(`/api/settings/smtp-config?user_id=${uid || ''}&email=${encodeURIComponent(email || '')}`);
    if (!res.ok) return;
    const cfg = await res.json();
    
    const hostEl = document.getElementById('smtp-host');
    const portEl = document.getElementById('smtp-port');
    const userEl = document.getElementById('smtp-user');
    const passEl = document.getElementById('smtp-password');
    const enChk = document.getElementById('smtp-enabled-chk');
    const badge = document.getElementById('smtp-status-badge');

    if (hostEl && cfg.smtp_host) hostEl.value = cfg.smtp_host;
    if (portEl && cfg.smtp_port) portEl.value = cfg.smtp_port;
    if (userEl && cfg.smtp_user) userEl.value = cfg.smtp_user;
    if (passEl && cfg.smtp_password_masked) passEl.value = cfg.smtp_password_masked;
    if (enChk && cfg.smtp_enabled !== undefined) enChk.checked = Boolean(cfg.smtp_enabled);

    if (badge) {
      if (cfg.smtp_enabled && cfg.smtp_user) {
        badge.innerText = 'Active (Live SMTP)';
        badge.className = 'px-2 py-0.5 rounded font-label-sm text-label-sm bg-tertiary-container/20 text-tertiary font-bold';
      } else {
        badge.innerText = 'Not Configured';
        badge.className = 'px-2 py-0.5 rounded font-label-sm text-label-sm bg-surface-container font-medium text-on-surface-variant';
      }
    }
  } catch (err) {
    console.warn("Failed to load SMTP config:", err);
  }
}

async function saveSmtpConfig() {
  const isAdmin = currentUser && Boolean(currentUser.is_admin || (currentUser.email && currentUser.email.toLowerCase().includes('admin')) || currentUser.role === 'admin' || currentUser.name === 'Administrator');
  if (!isAdmin) {
    showNotificationToast("Access denied: Administrator privileges required.", "error");
    return;
  }

  const host = document.getElementById('smtp-host').value.trim();
  const port = parseInt(document.getElementById('smtp-port').value) || 587;
  const user = document.getElementById('smtp-user').value.trim();
  const password = document.getElementById('smtp-password').value.trim();
  const enabled = document.getElementById('smtp-enabled-chk').checked;

  if (!user || !password) {
    showNotificationToast("Please enter your Gmail address and Google App Password.", "error");
    return;
  }

  try {
    const uid = currentUser ? currentUser.id : null;
    const email = currentUser ? currentUser.email : null;
    const res = await fetch('/api/settings/smtp-config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: uid,
        email: email,
        smtp_enabled: enabled,
        smtp_host: host,
        smtp_port: port,
        smtp_user: user,
        smtp_password: password
      })
    });
    const data = await res.json();
    if (data.success) {
      showNotificationToast("SMTP credentials saved! Real email dispatch is armed.", "success");
      loadSmtpSettings();
    } else {
      showNotificationToast("Failed to save SMTP: " + (data.error || "Unknown error"), "error");
    }
  } catch (err) {
    showNotificationToast("Failed to save SMTP: " + err.message, "error");
  }
}

async function sendTestSmtpEmail() {
  const isAdmin = currentUser && Boolean(currentUser.is_admin || (currentUser.email && currentUser.email.toLowerCase().includes('admin')) || currentUser.role === 'admin' || currentUser.name === 'Administrator');
  if (!isAdmin) {
    showNotificationToast("Access denied: Administrator privileges required.", "error");
    return;
  }

  const recipient = document.getElementById('smtp-test-recipient').value.trim();
  if (!recipient) {
    showNotificationToast("Please enter an email address to send the test message.", "error");
    return;
  }

  showNotificationToast(`Connecting to SMTP server and sending test email to ${recipient}...`, 'info');

  try {
    const uid = currentUser ? currentUser.id : null;
    const email = currentUser ? currentUser.email : null;
    const res = await fetch('/api/settings/test-smtp', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: uid,
        email: email,
        recipient_email: recipient
      })
    });
    const data = await res.json();
    if (!res.ok || !data.success) {
      showNotificationToast(data.error || "SMTP test failed.", "error");
      return;
    }
    showNotificationToast(`Success! Test email delivered to ${recipient}! Check your inbox.`, "success");
  } catch (err) {
    showNotificationToast("SMTP test failed: " + err.message, "error");
  }
}

window.saveSmtpConfig = saveSmtpConfig;
window.testSmtpConnection = sendTestSmtpEmail;
window.sendTestSmtpEmail = sendTestSmtpEmail;

/* =========================================================================
 * 5. LIVE WORKOUT STUDIO CONTROLLER (POWERED BY STANDALONE STREAKFIT CORE SDK)
 *    - Core AI & Biomechanics Model lives in `/static/core/pose_engine.js`
 *    - Auto-Matching UI Bridge lives in `/static/core/ui_adapter.js`
 *    - Replacing HTML/CSS UI never breaks pose tracking, FSM, or HUD updates!
 * ========================================================================= */

let availableCameraDevices = [];
let selectedCameraDeviceId = localStorage.getItem('streakfit_camera_device_id') || '';
function installAbsencePrompt(engine) {
  const dialog = document.getElementById('studio-absence');
  let missingSince = null;
  let lastSample = null;
  function reset() {
    missingSince = lastSample = null;
    if (dialog.open) dialog.close();
  }
  function resume() {
    reset();
  }
  document.getElementById('absence-continue').onclick = resume;
  dialog.oncancel = event => {
    event.preventDefault();
    resume();
  };
  document.getElementById('absence-end').onclick = () => {
    reset();
    if (!engine.isStreaming) return;
    engine.stop();
    window.speechSynthesis?.cancel();
    if (!isDemo) promptEndWorkoutModal();
  };
  engine.on('stateChange', ({type}) => {
    if (['cameraStarted', 'cameraStopped', 'exerciseChanged'].includes(type)) reset();
  });
  engine.on('telemetry', snap => {
    // A partial pose is enough to cancel the absence timer, even without a score.
    if (!engine.isStreaming || engine.isCalibrating || snap.person_visible !== false) {
      reset();
      return;
    }
    const now = performance.now();
    if (lastSample === null || now - lastSample > 2000) missingSince = now;
    lastSample = now;
    if (!dialog.open && now - missingSince >= 15000) dialog.showModal();
  });
}


function syncDailyGoalFromServerPayload(data) {
  if (!data || data.daily_completed === undefined) return;
  const completed = Number(data.daily_completed) || 0;
  const objective = Number(data.daily_objective) || 30;
  const dPct = Math.min(100, Math.round((completed / Math.max(1, objective)) * 100));

  const goalText = document.getElementById('dash-goal-text');
  const goalBar = document.getElementById('dash-goal-bar');
  const goalPct = document.getElementById('dash-goal-pct');

  if (goalText) goalText.innerText = `${completed} / ${objective} ${t('valid_reps') || 'Valid Reps'}`;
  if (goalBar) goalBar.style.width = `${dPct}%`;
  if (goalPct) {
    goalPct.innerText = `${dPct}%`;
    const ringEl = goalPct.closest('.ring');
    if (ringEl) {
      ringEl.style.background = `conic-gradient(var(--lime) ${dPct * 3.6}deg, var(--line) 0deg)`;
    }
  }
}

function ensureStreakFitCoreInitialized() {
  if (window.streakFitEngine && window.streakFitUIAdapter) {
    return window.streakFitEngine;
  }

  const EngineClass = window.PythonWsStudioEngine;

  if (typeof EngineClass !== 'function' || typeof window.StreakFitUIAdapter !== 'function') {
    console.error('[StreakFit] Core SDK scripts (ws_studio_engine.js / ui_adapter.js) are not loaded!');
    return null;
  }

  const engine = new EngineClass({
    // The browser only captures frames and renders Python verdicts.
    metadata: EXERCISE_DISPLAY_META,
    wsPath: '/ws/live',
    initialExercise: currentExercise || 'squat',
    calibrationSeconds: 3,
    syncWorkout: false,
    getTargetReps: () => getStudioTargetReps(),
    calcEloGain: () => 0
  });

  if (selectedCameraDeviceId) {
    engine.setCameraDevice(selectedCameraDeviceId);
  }

  const size = document.getElementById('capture-size');
  if (size) {
    size.onchange = () => {
      engine.options.captureHeight = Number(size.value);
      engine.options.captureWidth = Number(size.value) * 16 / 9;
    };
    size.onchange();
    engine.on('stateChange', () => {size.disabled = engine.starting || engine.isStreaming;});
  }
  // Keep global session variables synchronized for modals, circuits, events & logout
  installAbsencePrompt(engine);
  engine.on('telemetry', (snap) => {
    const exportButton = document.getElementById('export-timing');
    if (exportButton) exportButton.disabled = false;
    prevRepsCount = snap.reps_count || 0;
    prevInvalidCount = snap.invalid_reps_count || 0;
    currentExercise = snap.exercise || currentExercise;
    workoutSeconds = snap.workout_seconds || workoutSeconds;

    if (!snap.rep_just_completed && (snap.live_error || !snap.is_form_correct) && snap.has_person && (snap.state !== 'READY' || snap.feedback_code === 'WRIST_MOVED')) {
      triggerAudioCoach(snap);
    }
  });

  engine.on('rep', (snap) => {
    if (snap && snap.last_rep_detail) {
      appendLiveRepCard(snap.last_rep_detail, snap.exercise || currentExercise);
    }
  });

  engine.on('stateChange', (evt) => {
    const exportButton = document.getElementById('export-timing');
    if (exportButton && !engine.lastTelemetry) exportButton.disabled = true;
    isStreaming = Boolean(engine.isStreaming);
    webcamStream = engine.webcamStream || null;
    ws = engine.ws || null;
    if (evt.workoutSeconds !== undefined) {
      workoutSeconds = evt.workoutSeconds;
    }
    if (evt.type === 'cameraStarted') {
      lastSpeechTime = 0;
      lastLiveCue = '';
      wsSyncedRepsCount = 0;
      resetLiveRepList();
      refreshCameraDevicesList();
    } else if (['exerciseChanged','resetCompleted','cameraStopped'].includes(evt.type)) {
      currentExercise = evt.exercise || currentExercise;
      workoutSeconds = 0;
      prevRepsCount = 0;
      wsSyncedRepsCount = 0;
      prevInvalidCount = 0;
      lastSpeechTime = 0;
      resetLiveRepList();
    }
  });

  const adapter = new window.StreakFitUIAdapter(engine, {
    translate: (key, fallback) => t(key) || fallback,
    onRepAudio: (snap) => triggerAudioCoach(snap),
    onServerSync: (data) => {
      if (data && data.type === 'rep_synced') wsSyncedRepsCount++;
      syncDailyGoalFromServerPayload(data);
    },
    onCameraError: (err) => {
      showNotificationToast(
        (err && err.message ? err.message : 'Vui lòng cấp quyền trình duyệt.'),
        'error'
      );
    }
  });

  engine.on('stateChange', (ev) => {
    if (ev && ev.type === 'cameraStarted') {
      refreshCameraDevicesList();
    }
  });

  window.streakFitEngine = engine;
  window.streakFitUIAdapter = adapter;
  return engine;
}

async function refreshCameraDevicesList() {
  if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return;
  try {
    const devices = await navigator.mediaDevices.enumerateDevices();
    availableCameraDevices = devices.filter(d => d.kind === 'videoinput');
    const selects = [
      document.getElementById('studio-camera-device-select'),
      document.getElementById('studio-inline-camera-select')
    ].filter(Boolean);
    const badge = document.getElementById('phone-cam-detected-badge');
    if (selects.length === 0) return;

    let phoneFound = false;

    selects.forEach(select => {
      select.innerHTML = '';
      const autoOpt = document.createElement('option');
      autoOpt.value = '';
      autoOpt.innerText = 'Tự động (Camera mặc định / Laptop)';
      if (!selectedCameraDeviceId) autoOpt.selected = true;
      select.appendChild(autoOpt);

      availableCameraDevices.forEach((dev, idx) => {
        if (!dev.deviceId) return;
        const opt = document.createElement('option');
        opt.value = dev.deviceId;
        const label = dev.label || `Camera ${idx + 1}`;
        const isPhoneCam = /iriun|droidcam|camo|epoccam|phone|virtual/i.test(label);
        if (isPhoneCam) {
          opt.innerText = `[Điện thoại] ${label} (Ưu tiên 60 FPS)`;
          phoneFound = true;
        } else {
          opt.innerText = `[Laptop / USB] ${label}`;
        }
        if (dev.deviceId === selectedCameraDeviceId) {
          opt.selected = true;
        }
        select.appendChild(opt);
      });
    });

    if (badge) {
      badge.classList.toggle('hidden', !phoneFound);
    }
  } catch (e) {
    console.warn('enumerateDevices error:', e);
  }
}

function openPhoneCamModal() {
  const modal = document.getElementById('modal-phone-camera');
  if (modal) {
    modal.classList.remove('hidden');
    refreshCameraDevicesList();
  }
}

function closePhoneCamModal() {
  const modal = document.getElementById('modal-phone-camera');
  if (modal) modal.classList.add('hidden');
}

function onCameraDeviceSelected(deviceId) {
  selectedCameraDeviceId = deviceId || '';
  localStorage.setItem('streakfit_camera_device_id', selectedCameraDeviceId);
  ['studio-camera-device-select', 'studio-inline-camera-select'].forEach(id => {
    const el = document.getElementById(id);
    if (el && el.value !== selectedCameraDeviceId) el.value = selectedCameraDeviceId;
  });
  const engine = ensureStreakFitCoreInitialized();
  if (engine) engine.setCameraDevice(selectedCameraDeviceId);
}

function onInlineCameraSelected(deviceId) {
  onCameraDeviceSelected(deviceId);
  const engine = window.streakFitEngine;
  if (engine && engine.isStreaming) {
    engine.stop();
    engine.start();
  }
}

async function applySelectedCameraAndStart() {
  const select = document.getElementById('studio-camera-device-select');
  if (select && select.value) {
    onCameraDeviceSelected(select.value);
  }
  closePhoneCamModal();

  const engine = ensureStreakFitCoreInitialized();
  if (!engine) return;
  if (engine.isStreaming) {
    engine.stop();
    setTimeout(() => { engine.start(); }, 280);
  } else {
    await engine.start();
  }
}

async function toggleStudioWebcam() {
  const engine = ensureStreakFitCoreInitialized();
  if (!engine) return;
  if (window.streakFitUIAdapter) {
    window.streakFitUIAdapter.refreshBindings();
  }
  await engine.toggle();
}

const VALID_EXERCISES = ['squat', 'pushup', 'situp', 'pike_pushup', 'good_morning'];
const EXERCISE_DISPLAY_META = {
  squat: { name: 'Squat Kỹ Thuật', criteria: 'Hông ngang hoặc thấp hơn gối · Thân và bàn chân ổn định' },
  pushup: { name: 'Hít Đất (Push-up)', criteria: 'Góc khuỷu <= 98.5° · Giữ thẳng trục Vai–Hông–Cổ chân' },
  situp: { name: 'Gập Bụng (Sit-up)', criteria: 'Gập thân Vai–Hông–Gối <= 68° · Giữ bàn chân chạm sàn' },
  pike_pushup: { name: 'Pike Push-up (Vai)', criteria: 'Gập khuỷu <= 100° · Giữ tư thế chữ V ngược (hông <= 125°)' },
  good_morning: { name: 'Bodyweight Good Morning', criteria: 'Gập bản lề hông <= 105° · Giữ khớp gối >= 135°' },
};

function switchStudioExercise(type) {
  const normalized = VALID_EXERCISES.includes(type) ? type : 'squat';
  currentExercise = normalized;
  VALID_EXERCISES.forEach((ex) => {
    const btn = document.getElementById(`btn-studio-${ex}`);
    if (btn) btn.classList.toggle('active', ex === normalized);
  });
  const meta = EXERCISE_DISPLAY_META[normalized];
  const nameEl = document.getElementById('studio-exercise-name');
  const critEl = document.getElementById('studio-exercise-criteria');
  if (meta && nameEl) nameEl.innerText = meta.name;
  if (meta && critEl) critEl.innerText = meta.criteria;
  const engine = ensureStreakFitCoreInitialized();
  if (engine) {
    engine.setExercise(normalized);
  }
  if (activeCircuitStep && activeCircuitStep.exercise === normalized) {
    configureStudioForStep(activeCircuitStep);
  } else if (activeEvent && activeEvent.exercise === normalized) {
    configureStudioForEvent(activeEvent);
  }
}

function resetStudioMetricsUI() {
  prevRepsCount = 0;
  wsSyncedRepsCount = 0;
  prevInvalidCount = 0;
  const engine = ensureStreakFitCoreInitialized();
  if (engine) {
    engine.resetMetrics();
  }
  if (window.streakFitUIAdapter) {
    window.streakFitUIAdapter.renderResetState();
  }
}

function recalibrateStudio() {
  const engine = ensureStreakFitCoreInitialized();
  if (!engine) return;
  engine.startCalibration(3, () => {
    showNotificationToast(t('calibration_complete') || 'Đã hiệu chuẩn xong góc khớp!', 'success');
  });
}

function startStudioCalibrationCountdown(seconds = 3, onComplete) {
  const engine = ensureStreakFitCoreInitialized();
  if (engine) {
    engine.startCalibration(seconds, onComplete);
  } else if (typeof onComplete === 'function') {
    onComplete();
  }
}

/* =========================================================================
 * 6. BACKWARDS-COMPATIBLE TELEMETRY & SKELETON ADAPTER WRAPPERS
 * ========================================================================= */

function updateSegmentedBar(completed, target) {
  ensureStreakFitCoreInitialized();
  if (window.streakFitUIAdapter) {
    window.streakFitUIAdapter._updateSegmentedBar(completed, target || getStudioTargetReps());
  }
}

function updateStudioHUD(data, fpsVal, source = 'gpu') {
  const engine = ensureStreakFitCoreInitialized();
  if (!engine || !window.streakFitUIAdapter || !data) return;
  const snap = data.schema_version === '2.0'
    ? data
    : engine.buildSnapshot(data, fpsVal || 60, source);
  window.streakFitUIAdapter.renderTelemetry(snap);
}

function drawStudioSkeleton(landmarks, isCorrect) {
  const engine = ensureStreakFitCoreInitialized();
  if (!engine) return;
  engine.renderer.render(engine.canvasEl, engine.videoEl, landmarks, isCorrect);
}

window.recalibrateStudio = recalibrateStudio;
window.toggleCameraStream = toggleStudioWebcam;
window.toggleStudioWebcam = toggleStudioWebcam;
window.selectStudioExercise = switchStudioExercise;
window.switchStudioExercise = switchStudioExercise;
window.resetStudioMetricsUI = resetStudioMetricsUI;
window.updateStudioHUD = updateStudioHUD;
window.drawStudioSkeleton = drawStudioSkeleton;
window.openPhoneCamModal = openPhoneCamModal;
window.closePhoneCamModal = closePhoneCamModal;
window.onCameraDeviceSelected = onCameraDeviceSelected;
window.applySelectedCameraAndStart = applySelectedCameraAndStart;

/* =========================================================================
 * 7. AUDIO COACH (SPEECH SYNTHESIS)
 * ========================================================================= */

function toggleAudioVoice() {
  voiceEnabled = !voiceEnabled;
  if (!voiceEnabled) window.speechSynthesis?.cancel();
  const btn = document.getElementById('studio-voice-btn');
  if (btn) {
    if (voiceEnabled) {
      btn.className = 'btn primary';
      btn.innerHTML = `<span class="material-symbols-outlined text-[16px]">volume_up</span><span id="studio-voice-btn-text">${t('coach_voice_status_on') || 'HLV: BẬT'}</span>`;
    } else {
      btn.className = 'btn';
      btn.innerHTML = `<span class="material-symbols-outlined text-[16px]">volume_off</span><span id="studio-voice-btn-text">${t('coach_voice_status_off') || 'HLV: TẮT'}</span>`;
    }
  }
}

window.toggleStudioVoice = toggleAudioVoice;
window.toggleAudioVoice = toggleAudioVoice;

function triggerAudioCoach(data) {
  if (!voiceEnabled || !('speechSynthesis' in window) || !data) return;
  const now = Date.now();
  const detail = data.last_rep_detail;
  const vi = voiceLanguage === 'vi-VN';
  const cues = {
    SHALLOW_DEPTH: data.exercise === 'squat' ? 'Hông còn cao.' : 'Hạ ngực thêm.',
    HIP_SAG: 'Giữ hông thẳng.',
    HIP_PIKE: 'Hạ hông về trục thân.',
    INCOMPLETE_ROM: 'Gập thân thêm.',
    FOOT_LIFT: 'Giữ chân trên sàn.',
    SHALLOW_PIKE_PUSHUP: 'Gập khuỷu thêm.',
    COLLAPSED_HIP_ANGLE: 'Giữ tư thế chữ V.',
    INCOMPLETE_HIP_HINGE: 'Gập hông thêm.',
    EXCESSIVE_KNEE_FLEXION: 'Giảm độ khuỵu gối.',
    CHECK_EXERCISE: 'Kiểm tra bài tập.',
    KNEE_FLEXION: 'Duỗi thẳng gối.',
    WRIST_MOVED: 'Giữ tay cố định.',
    TORSO_LEAN: 'Bớt chúi người.',
    KNEE_VALGUS: 'Hướng gối theo mũi chân.',
    HEEL_RISE: 'Giữ gót chạm sàn.',
    DEPTH_UNCERTAIN: 'Chưa rõ độ sâu.',
    OCCLUSION: 'Bị che khuất.',
    UNNATURAL_ANGLE: 'Chưa rõ góc.'
  };
  if (data.rep_just_completed) {
    // Avoid cutting off a correction already being spoken when the rep closes.
    const justWarned = detail?.result === 'FAIL' && lastLiveCue && lastLiveCue === cues[detail.error_code]
      && now - lastSpeechTime < 1400;
    lastLiveCue = '';
    lastSpeechTime = now;
    if (justWarned) return;
    if (detail?.result === 'PASS') return speakVoice(vi ? String(data.reps_count) : 'Rep ' + data.reps_count);
    if (detail?.result === 'UNASSESSED') {
      const issues = {
        pose: 'Giữ người trong khung.', joints: 'Giữ rõ hông và gối.', ankles: 'Cho thấy cổ chân.',
        disagree: 'Hai chân lệch số đo.', projection: 'Thử quay ngang.', world: 'Thiếu dữ liệu 3D.',
        timing: 'Camera bị ngắt quãng.', single: 'Chưa thấy rõ một bên chân.',
        source: 'Mất tín hiệu 3D.', front: 'Thử quay ngang.', legs: 'Giữ chân trong khung.',
        brief: 'Chưa bắt rõ điểm thấp nhất.', gap: 'Mất dấu khi đo.', boundary: 'Hông gần ngang gối.',
        occlusion: 'Kiểm tra góc quay.'
      };
      return speakVoice(vi ? issues[detail.depth_issue] || cues[detail.error_code] || 'Chưa đo được.' : 'Unclear view.');
    }
    return speakVoice(vi ? cues[detail?.error_code] || 'Kiểm tra tư thế.' : 'Check form.');
  }
  if (now - lastSpeechTime < 2400) return;
  const cue = cues[data.live_error] || cues[data.feedback_code];
  if (!cue) return;
  lastLiveCue = cue;
  lastSpeechTime = now;
  speakVoice(vi ? cue : 'Check form.');
}

function speakVoice(text) {
  try {
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = voiceLanguage || 'vi-VN';
    const voices = window.speechSynthesis.getVoices();
    const voice = voices.find(v => v.lang === utterance.lang) ||
      voices.find(v => v.lang.split(/[-_]/)[0] === utterance.lang.slice(0, 2));
    if (voice) utterance.voice = voice;
    utterance.rate = 1.12;
    utterance.onerror = e => {
      if (!['canceled','interrupted'].includes(e.error)) console.warn('Coach audio:', e.error);
    };
    window.speechSynthesis.speak(utterance);
  } catch (e) {
    console.warn("TTS Error:", e);
  }
}

/* =========================================================================
 * 8. BENCHMARK REPOSITORY & VIDEO ANALYSIS
 * ========================================================================= */

let uploadGeneration = 0;
function invalidateUpload() {
  uploadGeneration++;
  document.getElementById('bench-result-video')?.pause();
  document.getElementById('bench-results-card')?.classList.add('hidden');
  document.getElementById('bench-progress-card')?.classList.add('hidden');
}

function setBenchmarkUploadExercise(type) {
  invalidateUpload();
  const normalized = VALID_EXERCISES.includes(type) ? type : 'squat';
  customUploadExercise = normalized;
  VALID_EXERCISES.forEach((ex) => {
    const btn = document.getElementById(`btn-bench-${ex}`);
    if (btn) btn.classList.toggle('active', ex === normalized);
  });
}

window.setBenchmarkUploadExercise = setBenchmarkUploadExercise;

let allBenchmarkSamples = [];
let currentBenchmarkFilter = 'all';

async function loadBenchmarkSamples() {
  const container = document.getElementById('benchmark-samples-list');
  if (!container) return;

  try {
    const res = await fetch('/api/benchmark-samples');
    if (!res.ok) throw new Error("API error");
    const data = await res.json();
    allBenchmarkSamples = data.samples || [];
    filterBenchmarkDataset(currentBenchmarkFilter);
  } catch (err) {
    container.innerHTML = `<p class="text-[var(--coral)]">Failed to load benchmark repository: ${err.message}</p>`;
  }
}

function filterBenchmarkDataset(filterType) {
  currentBenchmarkFilter = filterType;

  // Update button active states
  const filters = ['all', 'squat', 'pushup', 'long'];
  filters.forEach(f => {
    const btn = document.getElementById(`bench-filter-${f}`);
    if (btn) {
      if (f === filterType) {
        btn.classList.add('active');
      } else {
        btn.classList.remove('active');
      }
    }
  });

  let filtered = allBenchmarkSamples;
  if (filterType === 'squat') {
    filtered = allBenchmarkSamples.filter(s => s.exercise === 'squat');
  } else if (filterType === 'pushup') {
    filtered = allBenchmarkSamples.filter(s => s.exercise === 'pushup');
  } else if (filterType === 'long') {
    filtered = allBenchmarkSamples.filter(s => {
      const dur = s.duration_str || '';
      return dur.includes('min') || dur.includes('60s') || dur.includes('217s') || dur.includes('245s');
    });
  }

  renderBenchmarkCards(filtered);
}

window.filterBenchmarks = filterBenchmarkDataset;
window.filterBenchmarkDataset = filterBenchmarkDataset;

function renderBenchmarkCards(samples) {
  const container = document.getElementById('benchmark-samples-list');
  if (!container) return;
  container.innerHTML = '';

  if (samples.length === 0) {
    container.innerHTML = `
      <div class="col-span-full p-8 text-center card flat text-[var(--fg-2)]">
        ${t('no_samples_found')}
      </div>
    `;
    return;
  }

  samples.forEach(s => {
    const card = document.createElement('div');
    card.className = 'card p-5 flex flex-col justify-between gap-4 hover:border-[var(--lime)]/40 transition-all';

    const exerciseIcon = s.exercise === 'squat' 
      ? '<img src="/static/icons/weightlifter.svg" class="w-5 h-5 inline-block" alt="squat" />' 
      : '<img src="/static/icons/bicep.svg" class="w-5 h-5 inline-block" alt="pushup" />';
    const badgeColor = s.exercise === 'squat' ? 'chip lime' : 'chip cyan';
    const angleText = s.angle || 'Standard View';
    const durationText = s.duration_str || 'Standard';

    card.innerHTML = `
      <div class="flex flex-col gap-2">
        <div class="flex items-center flex-wrap gap-2">
          <span class="${badgeColor}">${s.exercise.toUpperCase()}</span>
          <span class="chip">
            <span class="material-symbols-outlined text-xs">videocam</span>
            ${angleText}
          </span>
          <span class="chip amber">
            <span class="material-symbols-outlined text-xs">timer</span>
            ${durationText}
          </span>
          <span class="font-mono text-xs text-[var(--fg-3)] ml-auto">${s.difficulty}</span>
        </div>
        <h3 class="font-display font-bold text-base text-[var(--fg)] flex items-center gap-2 mt-1">
          <span>${exerciseIcon}</span>
          <span>${s.title}</span>
        </h3>
        <p class="text-xs text-[var(--fg-2)]">${s.description}</p>
      </div>
      <div class="flex items-center justify-between pt-3 border-t border-[var(--border)]">
        <span class="font-mono text-xs text-[var(--fg-3)] truncate max-w-[160px] md:max-w-[200px]">${s.filename}</span>
        <button onclick="runBenchmarkAnalysis('${s.rel_path}', '${s.exercise}', '${s.title}')" class="btn primary !py-2 !px-3.5 !text-xs shrink-0">
          <span class="material-symbols-outlined text-sm">rocket_launch</span>
          <span data-i18n="btn_analyze_video">${t('btn_analyze_video')}</span>
        </button>
      </div>
    `;
    container.appendChild(card);
  });
}

async function runBenchmarkAnalysis(relPath, exercise, title) {
  const progressCard = document.getElementById('bench-progress-card');
  const resultsCard = document.getElementById('bench-results-card');
  const progressTitle = document.getElementById('bench-progress-title');

  if (progressCard) progressCard.classList.remove('hidden');
  if (resultsCard) resultsCard.classList.add('hidden');
  if (progressTitle) progressTitle.innerText = `Analyzing Benchmark Sample: ${title}...`;

  if (progressCard) progressCard.scrollIntoView({ behavior: 'smooth', block: 'center' });

  try {
    const response = await fetch('/api/analyze-benchmark', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ rel_path: relPath, exercise: exercise })
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.error || "Analysis failed");
    }

    const data = await response.json();
    displayBenchmarkResults(data);

  } catch (err) {
    showNotificationToast("Benchmark Analysis Failed: " + err.message, "error");
  } finally {
    if (progressCard) progressCard.classList.add('hidden');
  }
}

function handleBenchmarkUpload(event) {
  const file = event.target.files && event.target.files[0];
  if (file) {
    invalidateUpload();
    selectedVideoFile = file;
    const nameEl = document.getElementById('bench-file-name');
    if (nameEl) {
      nameEl.innerText = `${t('bench_selected_file') || 'Đã chọn:'} ${file.name} (${(file.size / (1024 * 1024)).toFixed(1)} MB)`;
      nameEl.classList.remove('hidden');
    }
    showNotificationToast(`Đã chọn video: ${file.name}. Nhấn "Phân tích video đã chọn" để bắt đầu!`, 'info');
  }
}

async function triggerBenchmarkUpload() {
  if (!selectedVideoFile) {
    const fileInput = document.getElementById('bench-video-input');
    if (fileInput) fileInput.click();
    showNotificationToast("Vui lòng chọn tệp video MP4/WebM để phân tích.", "info");
    return;
  }

  const progressCard = document.getElementById('bench-progress-card');
  const resultsCard = document.getElementById('bench-results-card');
  const progressTitle = document.getElementById('bench-progress-title');

  if (progressCard) progressCard.classList.remove('hidden');
  if (resultsCard) resultsCard.classList.add('hidden');
  if (progressTitle) progressTitle.innerText = `Đang phân tích ${selectedVideoFile.name}…`;

  progressCard.scrollIntoView({ behavior: 'smooth', block: 'center' });

  const generation = ++uploadGeneration;
  const formData = new FormData();
  formData.append('file', selectedVideoFile);
  formData.append('exercise', customUploadExercise);

  try {
    const response = await fetch('/api/upload-video', {
      method: 'POST',
      body: formData
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.error || "Analysis failed");
    }

    const data = await response.json();
    if (generation === uploadGeneration) displayBenchmarkResults(data);
  } catch (err) {
    if (generation === uploadGeneration) alert("Không phân tích được video. " + err.message);
  } finally {
    if (generation === uploadGeneration && progressCard) progressCard.classList.add('hidden');
  }
}

const REP_ERROR_LABELS_VN = {
  NONE: 'Đạt chuẩn kỹ thuật',
  HIP_PIKE: 'Nhổng hông', INCOMPLETE_ROM: 'Gập thân chưa đủ', FOOT_LIFT: 'Nhấc chân',
  SHALLOW_PIKE_PUSHUP: 'Hạ khuỷu chưa đủ sâu', COLLAPSED_HIP_ANGLE: 'Mất tư thế chữ V',
  INCOMPLETE_HIP_HINGE: 'Gập hông chưa đủ', EXCESSIVE_KNEE_FLEXION: 'Khuỵu gối quá mức',
  SHALLOW_DEPTH: 'Chưa đủ độ sâu',
  TORSO_LEAN: 'Đổ lưng quá mức (> 45,0°)',
  KNEE_VALGUS: 'Chụm gối vào trong (Valgus)',
  HEEL_RISE: 'Nhấc gót chân (≥ 18°)',
  HIP_SAG: 'Võng lưng / sụp hông (< 145°)',
  KNEE_FLEXION: 'Gập gối kéo dài',
  UNNATURAL_ANGLE: 'Góc khớp bất thường',
  OCCLUSION: 'Thiếu điểm khớp để chấm',
  DEPTH_UNCERTAIN: 'Chưa xác nhận độ sâu'
};

function createExpandableRepCard(rep, exerciseType, options = {}) {
  const isUnassessed = rep.result === 'UNASSESSED' || rep.assessment_status === 'unassessed';
  const isSuccess = !isUnassessed && rep.result === 'PASS';
  const badge = isUnassessed
    ? 'bg-amber-500/15 text-amber-300'
    : (isSuccess ? 'bg-[var(--lime)]/15 text-[var(--lime)]' : 'bg-red-500/15 text-red-400');
  const errCode = rep.error_code || 'NONE';
  const codes = rep.error_codes?.length ? rep.error_codes : [errCode];
  const errLabel = isUnassessed ? rep.feedback || rep.reason || 'Chưa đủ dữ liệu' :
    codes.map(c => REP_ERROR_LABELS_VN[c] || c).join(' · ');
  const repNum = rep.rep_num || rep.rep || 1;
  const quality = isSuccess && rep.quality != null ? `${Number(rep.quality).toFixed(1)}%` : '—';
  const duration = rep.duration_sec !== undefined ? rep.duration_sec : rep.durationSec;
  const durStr = duration !== undefined ? `${Number(duration).toFixed(2)}s` : '--';

  const tSec = Number(rep.time_stamp || 0);
  const mins = Math.floor(tSec / 60);
  const secs = Math.floor(tSec % 60);
  const timeStr = `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;

  const ex = rep.exercise_id || exerciseType;
  const rows = [];
  if (ex === 'pushup') {
    const elbow = rep.min_elbow_angle ?? rep.minAngle;
    const body = rep.min_body_angle ?? rep.minBodyAngle ?? rep.minBody;
    const sagPct = rep.posture_error_ratio !== undefined ? (Number(rep.posture_error_ratio) * 100) : null;
    const obsSec = rep.posture_observed_sec;
    const assessStatus = rep.assessment_status;
    const plankKnown = rep.posture_assessed ?? !isUnassessed;
    rows.push({
      label: 'Góc khuỷu min',
      val: elbow !== undefined ? `${Number(elbow).toFixed(1)}°` : '--',
      ref: 'Chuẩn ≤ 98,5°',
      bad: elbow !== undefined && Number(elbow) > 98.5
    });
    rows.push({
      label: 'Trục thân min',
      val: body !== undefined ? `${Number(body).toFixed(1)}°` : '--',
      ref: !plankKnown ? 'Chưa đủ dữ liệu trục thân' : 'Chuẩn ≥ 145,0°',
      bad: plankKnown && body !== undefined && Number(body) < 145.0
    });
    rows.push({
      label: 'Tỷ lệ lệch trục cao nhất',
      val: (plankKnown || errCode === 'HIP_SAG') && sagPct !== null ? `${sagPct.toFixed(1)}%` : '--',
      ref: 'Giới hạn ≤ 35,0%',
      bad: sagPct !== null && sagPct > 35.0
    });
    rows.push({
      label: 'TG quan sát trục thân',
      val: obsSec !== undefined ? `${Number(obsSec).toFixed(2)}s` : (assessStatus === 'assessed' ? 'Đủ góc' : 'Hạn chế'),
      ref: !plankKnown ? 'Thiếu cổ chân/chính diện' : 'Đủ Vai-Hông-Chân',
      bad: false
    });
    rows.push({ label: 'Thời lượng rep', val: durStr, ref: options.showTime ? `Mốc ${timeStr}` : 'Trực tiếp', bad: false });
    rows.push({ label: 'Điểm & Kết luận', val: `${quality} (${isSuccess ? 'ĐẠT' : errLabel})`, ref: rep.feedback || rep.reason || errLabel, bad: !isSuccess && !isUnassessed });
  } else if (ex !== 'squat') {
    const meta = EXERCISE_DISPLAY_META[ex];
    const unit = value => value == null ? '—' : Number(value).toFixed(1) + '°';
    const foot = ex === 'situp';
    rows.push({label:ex === 'pike_pushup' ? 'Góc khuỷu nhỏ nhất' : foot ? 'Gập thân · góc nhỏ nhất' : 'Góc hông nhỏ nhất',
      val:unit(rep.min_primary_angle),ref:meta?.criteria || ''});
    rows.push({label:foot ? 'Nâng chân tối đa' : ex === 'pike_pushup' ? 'Góc hông lớn nhất' : 'Góc gối nhỏ nhất',
      val:foot && rep.secondary_extreme != null ? (rep.secondary_extreme*100).toFixed(1)+'%' : unit(rep.secondary_extreme),
      ref:foot ? 'Theo chiều dài thân' : meta?.name || ''});
    rows.push({label:'Thời lượng rep',val:durStr,ref:options.showTime ? timeStr : 'Trực tiếp'});
    rows.push({label:'Kết luận',val:errLabel,ref:rep.feedback || rep.reason || '',bad:!isSuccess && !isUnassessed});
  } else {
    const knee = rep.min_knee_angle ?? rep.minAngle;
    const torso = rep.max_torso_angle ?? rep.maxTorso;
    const tech = rep.technique || {};
    if (tech.heel_checks) {
      const status = {heel_rise:'Nhấc gót',no_sustained_rise:'Không thấy nhấc gót',unassessed:'Chưa đủ dữ liệu'};
      for (const [side,label] of [['left','Gót trái'],['right','Gót phải']]) {
        const check = tech.heel_checks[side];
        rows.push({label, val:status[check], ref:'So với mốc đứng cùng bên', bad:check === 'heel_rise'});
      }
    }
    const oneLeg = tech.single_leg_samples;
    if (oneLeg && (oneLeg.left || oneLeg.right)) {
      rows.push({label:'Mẫu 3D chỉ rõ một chân', val:'Trái ' + oneLeg.left + ' · Phải ' + oneLeg.right,
        ref:'Cần 3 mẫu cùng bên để xác nhận độ sâu bằng một chân', bad:false});
    }
    if (tech.depth_bridged) rows.push({label:'Độ sâu quanh đáy',val:'Đã xác nhận',
      ref:'Hai mẫu rõ trước và sau khoảng ngắt ngắn',bad:false});
    const heelDeg = tech.heel_max_change_deg;
    const heelSec = tech.heel_rise_sec;
    const hipBottom = tech.hip_bottom_deg;
    const hipKneeRatio = tech.hip_below_knee_leg_ratio;
    const descentSec = tech.descent_sec;
    const ascentSec = tech.ascent_to_count_sec;
    rows.push({
      label: tech.depth_method === 'front_3d' ? 'Độ sâu ước tính · Chính diện 3D' :
        tech.depth_method === 'diagonal_3d' ? 'Độ sâu ước tính · Góc chéo 3D' : 'Độ sâu squat · 2D',
      val: ({below: 'Hông ngang hoặc thấp hơn gối', above: 'Hông cao hơn gối'})[tech.depth_check] || 'Chưa xác nhận',
      ref: tech.depth_supported_ratio == null || tech.depth_check === 'unassessed'
        ? 'Mục tiêu là hông ngang hoặc thấp hơn gối'
        : tech.depth_supported_ratio === 0 ? 'Hông ngang gối'
        : 'Hông ' + (tech.depth_supported_ratio > 0 ? 'thấp' : 'cao') + ' hơn gối khoảng ' +
          (Math.abs(tech.depth_supported_ratio) < .0005 ? 'dưới 0,1' : (100*Math.abs(tech.depth_supported_ratio)).toFixed(1).replace('.',',')) + '% chiều dài chân',
      bad: tech.depth_check === 'above'
    });
    rows.push({
      label: 'Góc gối nhỏ nhất',
      val: knee !== undefined ? `${Number(knee).toFixed(1)}°` : '--',
      ref: 'Dùng để theo dõi chuyển động',
      bad: false
    });
    rows.push({
      label: 'Nghiêng thân max',
      val: torso !== undefined ? `${Number(torso).toFixed(1)}°` : '--',
      ref: 'Trên 45° trong hơn 40% số mẫu của pha',
      bad: errCode === 'TORSO_LEAN'
    });
    rows.push({
      label: 'Đổi góc bàn chân' + (tech.heel_side === 'left' ? ' trái' : tech.heel_side === 'right' ? ' phải' : ''),
      val: heelDeg != null && tech.heel_check !== 'unassessed' ? `+${Number(heelDeg).toFixed(1)}° (${Number(heelSec || 0).toFixed(2)}s)` : 'Chưa đủ dữ liệu',
      ref: 'Tăng ≥ 18° trong ≥ 0,12 giây',
      bad: tech.heel_check === 'heel_rise' || errCode === 'HEEL_RISE'
    });
    rows.push({
      label: 'Góc hông đáy / Hông-Gối',
      val: hipBottom !== undefined && hipBottom !== null
        ? `${Number(hipBottom).toFixed(1)}° (${hipKneeRatio !== undefined && hipKneeRatio !== null ? `${(Number(hipKneeRatio) * 100).toFixed(1)}%` : '--'})`
        : '--',
      ref: 'Chênh hông–gối theo chân',
      bad: false
    });
    rows.push({
      label: 'Nhịp hạ / đẩy lên',
      val: (descentSec !== undefined && ascentSec !== undefined)
        ? `${Number(descentSec).toFixed(2)}s / ${Number(ascentSec).toFixed(2)}s`
        : durStr,
      ref: `Tổng ${durStr} · Mốc ${timeStr}`,
      bad: false
    });
    rows.push({ label: 'Điểm & Kết luận', val: isUnassessed ? 'Chưa chấm · Không tính lỗi' : `${quality} (${isSuccess ? 'ĐẠT' : errLabel})`,
      ref: rep.feedback || rep.reason || errLabel, bad: !isSuccess && !isUnassessed });
  }

  if (rep.unobserved?.length) rows.push({label:'Chưa quan sát được',val:rep.unobserved.map(c=>REP_ERROR_LABELS_VN[c] || c).join(' · '),ref:'Không suy đoán tiêu chí bị khuất'});
  const safe = text => String(text ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
  const card = document.createElement('div');
  card.dataset.exercise = ex;
  card.className = `rounded-xl border transition-all ${
    isUnassessed ? 'bg-amber-500/5 border-amber-500/30' :
      (isSuccess ? 'bg-[var(--panel-2)] border-[var(--line)]' : 'bg-red-500/5 border-red-500/30')
  }`;

  const headerBtn = document.createElement('div');
  headerBtn.className = 'p-2.5 flex items-center justify-between gap-2 cursor-pointer select-none';
  headerBtn.innerHTML = `
    <div class="flex items-center gap-2 min-w-0">
      <span class="font-mono text-[11px] font-bold px-2 py-0.5 rounded ${badge}">#${repNum}${options.showTime ? ` · ${timeStr}` : ''}</span>
      <span class="text-xs font-semibold truncate text-[var(--ink)]">${safe(errLabel)}</span>
    </div>
    <div class="flex items-center gap-2 shrink-0">
      <span class="font-mono text-xs font-bold ${isUnassessed ? 'text-amber-300' : (isSuccess ? 'text-[var(--lime)]' : 'text-red-400')}">${quality}</span>
      <span class="px-2 py-0.5 rounded font-mono text-[10px] font-bold ${badge}">${isUnassessed ? 'CHƯA CHẤM' : (isSuccess ? 'ĐẠT' : 'LỖI')}</span>
      <button type="button" class="rep-expand-btn w-6 h-6 rounded-md bg-[var(--panel)] border border-[var(--line)] flex items-center justify-center text-[var(--muted)] hover:text-[var(--ink)] transition-transform" aria-expanded="false" title="Xem chi tiết rep">
        <svg class="w-3.5 h-3.5 transition-transform duration-150" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.4"><path stroke-linecap="round" stroke-linejoin="round" d="M19 9l-7 7-7-7"/></svg>
      </button>
    </div>
  `;

  const body = document.createElement('div');
  body.className = 'hidden px-3 pb-3 pt-1.5 border-t border-[var(--line)]/60 grid grid-cols-2 gap-2 text-[11px]';
  body.innerHTML = rows.map(r => `
    <div class="p-2 rounded-lg bg-[var(--panel)] border border-[var(--line)]/50">
      <span class="block text-[10px] text-[var(--muted)]">${r.label}</span>
      <strong class="font-mono text-xs ${r.bad ? 'text-red-400' : 'text-[var(--ink)]'}">${safe(r.val)}</strong>
      <span class="block text-[10px] text-[var(--muted)] mt-0.5">${safe(r.ref)}</span>
    </div>
  `).join('');

  if (!isSuccess && rep.feedback) {
    const feedback = document.createElement('p');
    feedback.className = 'col-span-2 text-[var(--ink)]';
    feedback.textContent = rep.feedback;
    body.prepend(feedback);
  }

  const expandBtn = headerBtn.querySelector('.rep-expand-btn');
  const arrowSvg = expandBtn.querySelector('svg');
  const toggleExpand = () => {
    const open = body.classList.toggle('hidden') === false;
    expandBtn.setAttribute('aria-expanded', String(open));
    arrowSvg.style.transform = open ? 'rotate(180deg)' : 'rotate(0deg)';
  };

  expandBtn.addEventListener('click', (e) => {
    e.stopPropagation();
    toggleExpand();
  });
  headerBtn.addEventListener('click', () => {
    if (typeof options.onSeek === 'function') {
      options.onSeek(tSec);
    }
    toggleExpand();
  });

  card.appendChild(headerBtn);
  card.appendChild(body);
  return card;
}

function resetLiveRepList() {
  const list = document.getElementById('studio-rep-list');
  const cnt = document.getElementById('studio-rep-log-count');
  if (cnt) cnt.innerText = '0 rep';
  if (list) {
    list.innerHTML = `<div class="text-xs text-[var(--muted)] text-center py-3">Chưa có rep hoàn tất. Hãy bắt đầu tập!</div>`;
  }
}

function appendLiveRepCard(repDetail, exerciseType) {
  const list = document.getElementById('studio-rep-list');
  const cnt = document.getElementById('studio-rep-log-count');
  if (!list) return;
  if (list.children.length === 1 && list.firstElementChild && !list.firstElementChild.querySelector('.rep-expand-btn')) {
    list.innerHTML = '';
  }
  const card = createExpandableRepCard(repDetail, exerciseType, { showTime: false });
  list.prepend(card);
  if (cnt) {
    cnt.innerText = `${list.children.length} rep`;
  }
}

function displayBenchmarkResults(data) {
  const resultsCard = document.getElementById('bench-results-card');
  if (!resultsCard) return;

  resultsCard.classList.remove('hidden');

  // Exercise Tag
  const tag = document.getElementById('bench-result-tag');
  if (tag) tag.innerText = `EXERCISE: ${(data.exercise_type || 'squat').toUpperCase()}`;

  // Video Player
  const player = document.getElementById('bench-result-video');
  if (player) {
    player.src = data.video_url;
    player.load();
  }

  // Download Button
  const dlBtn = document.getElementById('bench-download-btn');
  if (dlBtn) {
    dlBtn.href = data.video_url;
    dlBtn.download = `assessment_${data.exercise_type}_${Date.now()}.mp4`;
  }

  // Summary Metrics
  const s = data.summary || {};
  const detectedExercise = data.exercise_type || s.exercise_name || 'squat';
  if (tag) tag.innerText = `EXERCISE: ${String(data.exercise_name || detectedExercise).toUpperCase()}`;
  document.getElementById('bench-val-reps').innerText = s.valid_reps || 0;
  document.getElementById('bench-inval-reps').innerText = s.invalid_reps || 0;
  const assessed = Number(s.valid_reps || 0) + Number(s.invalid_reps || 0);
  document.getElementById('bench-accuracy').innerText = assessed ? `${s.accuracy_percentage}% · đã chấm ${assessed}/${s.total_reps}` : 'Chưa đủ dữ liệu';
  document.getElementById('bench-unknown-reps').innerText = s.unassessed_reps ?? 0;
  document.getElementById('bench-calories').innerText = `${s.calories_burned || 0} kcal`;

  // Expandable Rep Cards List
  const timeline = document.getElementById('bench-timeline-list');
  timeline.innerHTML = '';

  const repDetails = s.rep_details || [];
  if (repDetails.length > 0) {
    repDetails.forEach(rep => {
      const card = createExpandableRepCard(rep, detectedExercise, {
        showTime: true,
        onSeek: (sec) => {
          if (player) {
            player.currentTime = Math.max(0, sec);
            player.play().catch(() => { /* Seek remains usable when autoplay is blocked. */ });
          }
        }
      });
      timeline.appendChild(card);
    });
  } else {
    timeline.innerHTML = `<div class="text-on-surface-variant font-label-sm text-center py-4">Chưa phát hiện rep hoàn tất nào.</div>`;
  }

  resultsCard.scrollIntoView({ behavior: 'smooth' });
}

/* =========================================================================
 * 9. NOTIFICATION TOAST UTILITY
 * ========================================================================= */

let notificationToastTimeout = null;
let notificationHideTimeout = null;

function hideNotificationToast() {
  const toast = document.getElementById('app-notification-toast');
  if (!toast) return;

  if (notificationToastTimeout) {
    clearTimeout(notificationToastTimeout);
    notificationToastTimeout = null;
  }
  if (notificationHideTimeout) {
    clearTimeout(notificationHideTimeout);
    notificationHideTimeout = null;
  }

  toast.classList.add('toast-anim-out');
  toast.style.pointerEvents = 'none';

  notificationHideTimeout = setTimeout(() => {
    toast.className = 'toast-hidden hidden';
    toast.style.display = 'none';
    toast.innerHTML = '';
  }, 280);
}

function showNotificationToast(msg, type = 'info') {
  let toast = document.getElementById('app-notification-toast');
  if (!toast) {
    toast = document.createElement('div');
    toast.id = 'app-notification-toast';
    document.body.appendChild(toast);
  }

  if (notificationToastTimeout) {
    clearTimeout(notificationToastTimeout);
    notificationToastTimeout = null;
  }
  if (notificationHideTimeout) {
    clearTimeout(notificationHideTimeout);
    notificationHideTimeout = null;
  }

  let variantClass = 'toast-info';
  let iconSvg = '<svg class="toast-icon w-5 h-5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>';

  if (type === 'success') {
    variantClass = 'toast-success';
    iconSvg = '<svg class="toast-icon w-5 h-5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"><path stroke-linecap="round" stroke-linejoin="round" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>';
  } else if (type === 'error') {
    variantClass = 'toast-error';
    iconSvg = '<svg class="toast-icon w-5 h-5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"><path stroke-linecap="round" stroke-linejoin="round" d="M12 9v3.75m9-.75a9 9 0 11-18 0 9 9 0 0118 0zm-9 3.75h.008v.008H12v-.008z"/></svg>';
  } else if (type === 'warning') {
    variantClass = 'toast-warning';
    iconSvg = '<svg class="toast-icon w-5 h-5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.5"><path stroke-linecap="round" stroke-linejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>';
  }

  toast.className = `${variantClass} toast-anim-out`;
  toast.style.display = 'flex';
  toast.style.pointerEvents = 'auto';
  toast.innerHTML = `
    ${iconSvg}
    <span class="break-words font-semibold text-xs leading-snug flex-1 select-text"></span>
    <button type="button" onclick="hideNotificationToast()" class="ml-2 p-1 rounded-md opacity-60 hover:opacity-100 transition-opacity flex items-center justify-center shrink-0 cursor-pointer" aria-label="Close">
      <svg class="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2.2"><path stroke-linecap="round" stroke-linejoin="round" d="M6 18L18 6M6 6l12 12"/></svg>
    </button>
  `;

  toast.querySelector("span").textContent = msg;
  // Trigger smooth enter
  requestAnimationFrame(() => {
    toast.classList.remove('toast-anim-out');
  });

  notificationToastTimeout = setTimeout(() => {
    hideNotificationToast();
  }, 4200);
}

window.showNotificationToast = showNotificationToast;
window.hideNotificationToast = hideNotificationToast;

/* =========================================================================
 * 10. INITIALIZATION
 * ========================================================================= */

document.addEventListener('DOMContentLoaded', () => {
  // Initialize Light / Dark theme mode
  initThemeMode();

  // Apply stored language translations
  if (typeof applyTranslations === 'function') {
    applyTranslations(currentLang || 'vi');
  }

  if (isDemo) {
    const zone = document.getElementById('upload-zone');
    zone.ondragover = event => event.preventDefault();
    zone.ondrop = event => {
      event.preventDefault();
      handleBenchmarkUpload({target:event.dataTransfer});
    };
    switchView('studio');
    ensureStreakFitCoreInitialized();
    refreshCameraDevicesList();
    return;
  }

  // Pre-fetch rank tiers roadmap
  fetchRankTiers();

  // Check authentication gatekeeper
  checkAuthGate();

  // Attach Danger Alert toggle change
  const alertToggle = document.getElementById('streak-danger-toggle');
  if (alertToggle) {
    alertToggle.addEventListener('change', handleAlertToggleChange);
  }

  // Initialize Standalone Core Biomechanics SDK & Auto-Matching UI Adapter
  ensureStreakFitCoreInitialized();
  refreshCameraDevicesList();

  // Preload benchmark repository
  loadBenchmarkSamples();
});
