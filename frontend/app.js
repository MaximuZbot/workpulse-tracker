/**
 * WorkPulse Frontend Application Logic
 * Real-time monitoring, Call Mode management, Activity & Call Editor, and Proof-of-Work generator.
 */

// Global State
let currentDate = new Date().toISOString().split('T')[0];
let activeCall = null;
let activeTask = null;
let appsChart = null;
let tabsChart = null;
let hourlyChart = null;
let isCallModalOpen = false;

// DOM Elements
const datePicker = document.getElementById('datePicker');
const focusInput = document.getElementById('focusInput');
const saveFocusBtn = document.getElementById('saveFocusBtn');
const callToggleBtn = document.getElementById('callToggleBtn');
const callToggleText = document.getElementById('callToggleText');
const taskToggleBtn = document.getElementById('taskToggleBtn');
const taskToggleText = document.getElementById('taskToggleText');
const hideAppBtn = document.getElementById('hideAppBtn');

// Live Ticker Elements
const liveAppName = document.getElementById('liveAppName');
const liveTabContainer = document.getElementById('liveTabContainer');
const liveTabTitle = document.getElementById('liveTabTitle');
const liveCategory = document.getElementById('liveCategory');
const liveIdleBadge = document.getElementById('liveIdleBadge');
const liveCallBanner = document.getElementById('liveCallBanner');
const liveCallTimer = document.getElementById('liveCallTimer');
const liveTaskBanner = document.getElementById('liveTaskBanner');
const liveTaskTimer = document.getElementById('liveTaskTimer');

// Report Refresher Elements
const refreshReportBtn = document.getElementById('refreshReportBtn');
const reportRefreshedBadge = document.getElementById('reportRefreshedBadge');

// Metrics
const metricWorkTime = document.getElementById('metricWorkTime');
const metricCallTime = document.getElementById('metricCallTime');
const metricCallCount = document.getElementById('metricCallCount');
const metricIdleTime = document.getElementById('metricIdleTime');
const metricProductivityScore = document.getElementById('metricProductivityScore');
const callCountBadge = document.getElementById('callCountBadge');

// Toast
function showToast(msg) {
  const toast = document.getElementById('toast');
  const toastMsg = document.getElementById('toastMsg');
  toastMsg.textContent = msg;
  toast.classList.remove('translate-y-20', 'opacity-0');
  setTimeout(() => {
    toast.classList.add('translate-y-20', 'opacity-0');
  }, 3200);
}

// Format Seconds Helper
function formatSeconds(sec) {
  if (!sec || sec < 0) return '0m';
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  const s = sec % 60;
  if (h > 0) return `${h}h ${m}m`;
  if (m > 0) return `${m}m`;
  return `${s}s`;
}

function formatTimeOnly(isoString) {
  if (!isoString) return '';
  try {
    const d = new Date(isoString);
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  } catch (e) {
    return isoString.split('T')[1]?.substring(0, 5) || isoString;
  }
}

// Category Badge Color Helper
function getCategoryBadge(cat) {
  const map = {
    'Ad Post & Content': 'bg-gradient-to-r from-amber-500/20 to-orange-500/20 text-orange-300 border-orange-500/40',
    'Content Writing': 'bg-orange-500/15 text-orange-300 border-orange-500/30',
    'Antigravity AI Development': 'bg-purple-500/15 text-purple-300 border-purple-500/40',
    'Development': 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30',
    'Browsing & Research': 'bg-sky-500/15 text-sky-400 border-sky-500/30',
    'Calls & Meetings': 'bg-rose-500/15 text-rose-400 border-rose-500/30',
    'Communication': 'bg-indigo-500/15 text-indigo-400 border-indigo-500/30',
    'Productivity & Notes': 'bg-purple-500/15 text-purple-400 border-purple-500/30',
    'Office & Data': 'bg-blue-500/15 text-blue-400 border-blue-500/30',
    'Documentation': 'bg-teal-500/15 text-teal-400 border-teal-500/30',
    'Design': 'bg-fuchsia-500/15 text-fuchsia-400 border-fuchsia-500/30',
    'Break / Idle': 'bg-amber-500/15 text-amber-400 border-amber-500/30',
  };
  const cls = map[cat] || 'bg-slate-700/50 text-slate-300 border-slate-600/40';
  return `<span class="px-2 py-0.5 text-[10px] font-semibold border rounded-md ${cls}">${cat}</span>`;
}

// --- INITIALIZATION ---
document.addEventListener('DOMContentLoaded', () => {
  datePicker.value = currentDate;
  lucide.createIcons();
  setupTabs();
  setupModals();
  setupEventListeners();

  // Initial Data Fetch
  pollLiveStatus();
  refreshAllData();

  // Polling Interval for real-time tracking ticker
  setInterval(pollLiveStatus, 1500);
});

// Tab Navigation
function setupTabs() {
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const targetId = btn.getAttribute('data-tab');

      // Update button classes
      document.querySelectorAll('.tab-btn').forEach(b => {
        b.classList.remove('active', 'text-indigo-400', 'bg-indigo-500/10', 'border', 'border-indigo-500/20');
        b.classList.add('text-slate-400');
      });
      btn.classList.add('active', 'text-indigo-400', 'bg-indigo-500/10', 'border', 'border-indigo-500/20');
      btn.classList.remove('text-slate-400');

      // Show target tab pane
      document.querySelectorAll('.tab-pane').forEach(p => p.classList.add('hidden'));
      document.getElementById(targetId)?.classList.remove('hidden');

      lucide.createIcons();

      // Trigger redraws if needed
      if (targetId === 'tab-dashboard') {
        appsChart?.resize();
        tabsChart?.resize();
        hourlyChart?.resize();
      } else if (targetId === 'tab-proof') {
        loadProofReport();
      }
    });
  });
}

function setupEventListeners() {
  // Date picker change
  datePicker.addEventListener('change', (e) => {
    currentDate = e.target.value;
    refreshAllData();
  });

  // Focus / Why Save
  saveFocusBtn.addEventListener('click', saveCurrentFocus);
  focusInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') saveCurrentFocus();
  });

  // Call Mode Toggle Button
  callToggleBtn.addEventListener('click', handleCallToggleClick);

  // Dedicated Task Timer Button (e.g. Ad Post, Graphic Design)
  taskToggleBtn.addEventListener('click', handleTaskToggleClick);

  // Hide Tracker Button
  hideAppBtn?.addEventListener('click', handleHideAppClick);

  // Refresh Report Now Button
  refreshReportBtn?.addEventListener('click', handleRefreshReportClick);

  // Task Preset Buttons
  document.querySelectorAll('.task-preset-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const t = btn.getAttribute('data-title');
      const c = btn.getAttribute('data-cat');
      if (t) document.getElementById('startTaskTitle').value = t;
      if (c) document.getElementById('startTaskCategory').value = c;
    });
  });

  // Confirm Start Task
  document.getElementById('confirmStartTaskBtn').addEventListener('click', async () => {
    const title = document.getElementById('startTaskTitle').value.trim() || 'Working on Ad Post';
    const cat = document.getElementById('startTaskCategory').value;
    const link = document.getElementById('startTaskLink').value.trim();
    const remarks = document.getElementById('startTaskRemarks').value.trim();

    try {
      const res = await fetch('/api/task/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: title,
          category: cat,
          deliverable_link: link,
          remarks: remarks
        })
      });
      closeAllModals();
      showToast(`🎯 Task timer started: "${title}"!`);
      pollLiveStatus();
      refreshAllData();
    } catch (e) {
      alert('Failed to start task: ' + e);
    }
  });

  // Confirm End Task
  document.getElementById('confirmEndTaskBtn').addEventListener('click', async () => {
    const remarks = document.getElementById('endTaskRemarks').value.trim();
    const link = document.getElementById('endTaskLink').value.trim();

    try {
      const res = await fetch('/api/task/end', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          task_id: activeTask?.id,
          remarks: remarks,
          deliverable_link: link
        })
      });
      closeAllModals();
      showToast('✅ Task deliverable saved to daily record!');
      pollLiveStatus();
      refreshAllData();
    } catch (e) {
      alert('Failed to complete task: ' + e);
    }
  });

  // Confirm Start Call
  document.getElementById('confirmStartCallBtn').addEventListener('click', async () => {
    const contact = document.getElementById('startCallContact').value.trim();
    const platform = document.getElementById('startCallPlatform').value;
    const reason = document.getElementById('startCallReason').value.trim();

    try {
      const res = await fetch('/api/call/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ contact_name: contact, platform, reason_why: reason })
      });
      const data = await res.json();
      closeAllModals();
      showToast('📞 Call started - tracking active duration!');
      pollLiveStatus();
      refreshAllData();
    } catch (e) {
      alert('Failed to start call: ' + e);
    }
  });

  // Confirm End Call
  document.getElementById('confirmEndCallBtn').addEventListener('click', async () => {
    const reason = document.getElementById('endCallReason').value.trim();
    const outcome = document.getElementById('endCallOutcome').value.trim();
    const notes = document.getElementById('endCallNotes').value.trim();

    try {
      const res = await fetch('/api/call/end', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          call_id: activeCall?.id,
          reason_why: reason,
          outcome: outcome,
          notes: notes
        })
      });
      const data = await res.json();
      closeAllModals();
      showToast('✅ Call ended & remarks saved to your daily record!');
      pollLiveStatus();
      refreshAllData();
    } catch (e) {
      alert('Failed to end call: ' + e);
    }
  });

  // Manual Activity Modal
  document.getElementById('addManualBtn').addEventListener('click', () => {
    const now = new Date();
    const oneHourAgo = new Date(now.getTime() - 60 * 60 * 1000);
    document.getElementById('manualStartTime').value = oneHourAgo.toTimeString().substring(0, 5);
    document.getElementById('manualEndTime').value = now.toTimeString().substring(0, 5);
    openModal('manualModal');
  });

  document.getElementById('saveManualBtn').addEventListener('click', async () => {
    const title = document.getElementById('manualTitle').value.trim() || 'Offline Work';
    const sTime = document.getElementById('manualStartTime').value;
    const eTime = document.getElementById('manualEndTime').value;
    const why = document.getElementById('manualWhy').value.trim();
    const category = document.getElementById('manualCategory').value;

    const startIso = `${currentDate}T${sTime}:00`;
    const endIso = `${currentDate}T${eTime}:00`;

    try {
      await fetch('/api/activity/manual', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          start_time: startIso,
          end_time: endIso,
          app_name: 'Manual Entry',
          window_title: title,
          category: category,
          intent_why: why
        })
      });
      closeAllModals();
      showToast('Manual work logged successfully!');
      refreshAllData();
    } catch (e) {
      alert('Error saving manual work: ' + e);
    }
  });

  // Save Activity Edit
  document.getElementById('saveActBtn').addEventListener('click', async () => {
    const actId = document.getElementById('editActId').value;
    const cat = document.getElementById('editActCategory').value;
    const why = document.getElementById('editActWhy').value.trim();
    const notes = document.getElementById('editActNotes').value.trim();

    try {
      await fetch(`/api/activity/${actId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ category: cat, intent_why: why, notes: notes })
      });
      closeAllModals();
      showToast('Activity updated!');
      refreshAllData();
    } catch (e) {
      alert('Error updating activity: ' + e);
    }
  });

  // Delete Activity
  document.getElementById('deleteActBtn').addEventListener('click', async () => {
    if (!confirm('Are you sure you want to delete this activity block?')) return;
    const actId = document.getElementById('editActId').value;
    try {
      await fetch(`/api/activity/${actId}`, { method: 'DELETE' });
      closeAllModals();
      showToast('Activity block removed');
      refreshAllData();
    } catch (e) {
      alert('Error deleting activity: ' + e);
    }
  });

  // Save Call Edit
  document.getElementById('saveCallBtn').addEventListener('click', async () => {
    const callId = document.getElementById('editCallId').value;
    const contact = document.getElementById('editCallContact').value.trim();
    const platform = document.getElementById('editCallPlatform').value;
    const reason = document.getElementById('editCallReason').value.trim();
    const notes = document.getElementById('editCallNotes').value.trim();
    const outcome = document.getElementById('editCallOutcome').value.trim();

    try {
      await fetch(`/api/call/${callId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          contact_name: contact,
          platform: platform,
          reason_why: reason,
          notes: notes,
          outcome: outcome
        })
      });
      closeAllModals();
      showToast('Call details updated!');
      refreshAllData();
    } catch (e) {
      alert('Error updating call: ' + e);
    }
  });

  // Delete Call
  document.getElementById('deleteCallBtn').addEventListener('click', async () => {
    if (!confirm('Delete this call log?')) return;
    const callId = document.getElementById('editCallId').value;
    try {
      await fetch(`/api/call/${callId}`, { method: 'DELETE' });
      closeAllModals();
      showToast('Call deleted');
      refreshAllData();
    } catch (e) {
      alert('Error deleting call: ' + e);
    }
  });

  // Copy Standup Report
  document.getElementById('copyStandupBtn').addEventListener('click', async () => {
    const text = document.getElementById('reportPreview').textContent;
    if (!text) return;
    try {
      await navigator.clipboard.writeText(text);
      showToast('📋 Standup copied to clipboard! Ready to paste into Slack/Teams.');
    } catch (e) {
      // Fallback
      const ta = document.createElement('textarea');
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      document.body.removeChild(ta);
      showToast('📋 Standup copied to clipboard!');
    }
  });

  // Open Chrome Tabs Viewer Modal
  document.getElementById('liveOpenTabsBadge')?.addEventListener('click', () => {
    const urlEl = document.getElementById('modalActiveUrl');
    const list = document.getElementById('modalOpenTabsList');
    urlEl.textContent = window._latestActiveUrl || 'No active URL detected';
    list.innerHTML = '';
    const tabs = window._latestOpenTabs || [];
    if (tabs.length === 0) {
      list.innerHTML = '<div class="text-xs text-slate-500 py-2">No open tabs detected.</div>';
    } else {
      tabs.forEach((t, idx) => {
        const item = document.createElement('div');
        item.className = 'p-2.5 rounded-lg bg-surface-850 border border-slate-800 text-xs text-slate-200 flex items-center justify-between';
        item.innerHTML = `
          <div class="flex items-center space-x-2 truncate mr-2">
            <span class="text-[10px] text-slate-500 font-mono">#${idx+1}</span>
            <span class="w-1.5 h-1.5 rounded-full bg-sky-400 flex-shrink-0"></span>
            <span class="truncate font-medium text-slate-200" title="${t}">${t}</span>
          </div>
          <span class="text-[10px] text-sky-400/80 bg-sky-950/60 px-2 py-0.5 rounded border border-sky-800/30 flex-shrink-0">Live</span>
        `;
        list.appendChild(item);
      });
    }
    openModal('openTabsModal');
  });
}

function handleCallToggleClick() {
  if (activeCall) {
    // Currently ON CALL -> Open End Call Modal
    document.getElementById('endCallReason').value = activeCall.reason_why || '';
    document.getElementById('endCallOutcome').value = activeCall.outcome || '';
    document.getElementById('endCallNotes').value = activeCall.notes || '';
    openModal('endCallModal');
  } else {
    // Currently OFF CALL -> Open Start Call Modal
    document.getElementById('startCallContact').value = '';
    document.getElementById('startCallReason').value = '';
    openModal('startCallModal');
  }
}

function handleTaskToggleClick() {
  if (activeTask) {
    // Currently ACTIVE TASK -> Open End Task Modal
    document.getElementById('endTaskTitleLabel').textContent = activeTask.title || 'Ad Post & Content';
    document.getElementById('endTaskDurationLabel').textContent = formatSeconds(activeTask.duration_sec);
    document.getElementById('endTaskRemarks').value = activeTask.remarks || '';
    document.getElementById('endTaskLink').value = activeTask.deliverable_link || '';
    openModal('endTaskModal');
  } else {
    // Currently NO ACTIVE TASK -> Open Start Task Modal
    document.getElementById('startTaskTitle').value = 'Working on Ad Post';
    document.getElementById('startTaskCategory').value = 'Ad Post & Content';
    document.getElementById('startTaskLink').value = '';
    document.getElementById('startTaskRemarks').value = '';
    openModal('startTaskModal');
  }
}

async function handleHideAppClick() {
  try {
    await fetch('/api/app/hide', { method: 'POST' });
    showToast('👻 WorkPulse minimized to background. Tracking continues seamlessly!');
  } catch (e) {
    showToast('👻 WorkPulse running in background.');
  }
}

async function handleRefreshReportClick() {
  const icon = document.getElementById('refreshIcon');
  if (icon) icon.classList.add('animate-spin');
  try {
    const res = await fetch(`/api/report/refresh?date=${currentDate}`, { method: 'POST' });
    const data = await res.json();
    if (data.report && data.report.markdown) {
      document.getElementById('reportPreview').textContent = data.report.markdown;
    }
    if (data.refreshed_at && reportRefreshedBadge) {
      reportRefreshedBadge.textContent = `Refreshed: ${data.refreshed_at}`;
      reportRefreshedBadge.classList.remove('hidden');
    }
    await refreshAllData();
    showToast('🔄 Report refreshed with latest live data & remarks!');
  } catch (e) {
    showToast('Failed to refresh report: ' + e);
  } finally {
    if (icon) icon.classList.remove('animate-spin');
  }
}

// Modal Helpers
function setupModals() {
  document.querySelectorAll('.modal-close').forEach(btn => {
    btn.addEventListener('click', closeAllModals);
  });

  document.querySelectorAll('.modal').forEach(m => {
    m.addEventListener('click', (e) => {
      if (e.target === m) closeAllModals();
    });
  });
}

function openModal(modalId) {
  closeAllModals();
  const m = document.getElementById(modalId);
  if (m) {
    m.classList.remove('hidden');
    lucide.createIcons();
  }
}

function closeAllModals() {
  document.querySelectorAll('.modal').forEach(m => m.classList.add('hidden'));
}

// --- API ACTIONS ---

async function saveCurrentFocus() {
  const text = focusInput.value.trim();
  if (!text) return;
  try {
    await fetch('/api/intent', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ intent: text })
    });
    showToast(`🎯 Focus saved: "${text}"`);
    pollLiveStatus();
  } catch (e) {
    console.error('Failed to set focus:', e);
  }
}

async function pollLiveStatus() {
  try {
    const res = await fetch('/api/status');
    const data = await res.json();
    const t = data.tracker;

    // Active App & Tab display
    liveAppName.textContent = t.app_name || 'Idle / Background';
    liveCategory.textContent = t.category || 'General';

    // Antigravity & Active Folder
    const agContainer = document.getElementById('liveAntigravityContainer');
    const folderBadge = document.getElementById('liveFolderBadge');
    if (t.is_antigravity || t.active_folder) {
      agContainer.classList.remove('hidden');
      folderBadge.textContent = `📁 ${t.active_folder || t.project_name || 'Desktop'}`;
      folderBadge.title = `Full Path: ${t.active_folder}\nTask: ${t.antigravity_task || ''}`;
    } else {
      agContainer.classList.add('hidden');
    }

    // Chrome Active Tab & Open Tabs
    if (t.tab_title) {
      liveTabContainer.classList.remove('hidden');
      liveTabTitle.textContent = `${t.tab_title} (${t.domain || 'web'})`;
      liveTabTitle.title = t.active_url ? `${t.tab_title}\nURL: ${t.active_url}` : t.tab_title;
    } else {
      liveTabContainer.classList.add('hidden');
    }

    const openTabsBadge = document.getElementById('liveOpenTabsBadge');
    const openTabsCount = document.getElementById('liveOpenTabsCount');
    if (t.open_tabs && t.open_tabs.length > 0) {
      openTabsBadge.classList.remove('hidden');
      openTabsCount.textContent = `${t.open_tabs.length} open tabs`;
      window._latestOpenTabs = t.open_tabs;
      window._latestActiveUrl = t.active_url;
    } else {
      openTabsBadge.classList.add('hidden');
    }

    // Idle indicator
    if (t.is_idle) {
      liveIdleBadge.className = 'text-amber-400 font-medium';
      liveIdleBadge.textContent = `Away (${t.idle_seconds}s idle)`;
    } else {
      liveIdleBadge.className = 'text-emerald-400 font-medium';
      liveIdleBadge.textContent = 'Active (0s idle)';
    }

    // Focus / Intent bar prefill if empty and unfocused
    if (t.intent_why && !focusInput.value && document.activeElement !== focusInput) {
      focusInput.value = t.intent_why;
    }

    // Call Mode status & button styling
    activeCall = t.active_call;
    if (activeCall) {
      callToggleBtn.className = 'px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold flex items-center gap-1.5 shadow-lg transition-all duration-200 bg-rose-600 hover:bg-rose-500 text-white shadow-rose-600/30 call-active-glow';
      const durStr = formatSeconds(activeCall.duration_sec);
      callToggleText.textContent = `In Call (${durStr}) - End Call`;
      
      liveCallBanner.classList.remove('hidden');
      liveCallTimer.textContent = `CALL WITH ${activeCall.contact_name || 'MEETING'}: ${durStr}`;
    } else {
      callToggleBtn.className = 'px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold flex items-center gap-1.5 shadow-lg transition-all duration-200 bg-emerald-600 hover:bg-emerald-500 text-white shadow-emerald-600/25';
      callToggleText.textContent = 'Start Call';
      liveCallBanner.classList.add('hidden');
    }

    // Task Mode status & button styling (e.g. Ad Post, Graphic Design)
    activeTask = t.active_task;
    if (activeTask) {
      taskToggleBtn.className = 'px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold flex items-center gap-1.5 shadow-lg transition-all duration-200 bg-amber-500 hover:bg-amber-400 text-white shadow-amber-500/30 animate-pulse';
      const taskSec = t.task_timer_sec || activeTask.duration_sec || 0;
      const taskDur = formatSeconds(taskSec);
      taskToggleText.textContent = `Finish Task (${taskDur})`;

      liveTaskBanner.classList.remove('hidden');
      liveTaskTimer.textContent = `TASK: ${activeTask.title} (${taskDur})`;
    } else {
      taskToggleBtn.className = 'px-3.5 py-2 rounded-xl text-xs sm:text-sm font-semibold flex items-center gap-1.5 shadow-lg transition-all duration-200 bg-amber-600 hover:bg-amber-500 text-white shadow-amber-600/25';
      taskToggleText.textContent = 'Start Task';
      liveTaskBanner.classList.add('hidden');
    }

    // If today is currently selected date, update top KPI numbers in real time
    const todayStr = new Date().toISOString().split('T')[0];
    if (currentDate === todayStr && data.today) {
      metricWorkTime.textContent = data.today.work_hours || '0m';
      metricCallTime.textContent = data.today.call_hours || '0m';
      metricIdleTime.textContent = data.today.idle_hours || '0m';

      const totalWork = data.today.work_sec || 0;
      const totalIdle = data.today.idle_sec || 0;
      const ratio = (totalWork + totalIdle) > 0 ? Math.round((totalWork / (totalWork + totalIdle)) * 100) : 100;
      metricProductivityScore.textContent = `${ratio}%`;
    }

  } catch (e) {
    // Silent catch for polling
  }
}

async function refreshAllData() {
  await Promise.all([
    loadSummary(),
    loadTimeline(),
    loadCalls(),
    loadProofReport()
  ]);
  lucide.createIcons();
}

async function loadSummary() {
  try {
    const res = await fetch(`/api/summary?date=${currentDate}`);
    const data = await res.json();

    // Metrics Cards
    metricWorkTime.textContent = data.active_hours_formatted || '0m';
    metricCallTime.textContent = data.call_hours_formatted || '0m';
    metricCallCount.textContent = `${data.calls?.length || 0} calls`;
    metricIdleTime.textContent = data.idle_hours_formatted || '0m';
    callCountBadge.textContent = data.calls?.length || 0;

    const workSec = data.total_work_sec || 0;
    const idleSec = data.total_idle_sec || 0;
    const score = (workSec + idleSec) > 0 ? Math.round((workSec / (workSec + idleSec)) * 100) : 100;
    metricProductivityScore.textContent = `${score}%`;

    // 1. Render Apps Chart & List
    renderAppsChart(data.apps);

    // 2. Render Chrome Tabs Chart & List
    renderTabsChart(data.chrome_tabs);

    // 3. Render Hourly Distribution Chart
    renderHourlyChart(data.hourly);

  } catch (e) {
    console.error('Failed to load summary:', e);
  }
}

function renderAppsChart(apps) {
  const listEl = document.getElementById('appsList');
  const noMsg = document.getElementById('noAppsMsg');
  listEl.innerHTML = '';

  if (!apps || apps.length === 0) {
    noMsg.classList.remove('hidden');
    if (appsChart) appsChart.destroy();
    return;
  }
  noMsg.classList.add('hidden');

  // List breakdown
  apps.forEach(a => {
    const item = document.createElement('div');
    item.className = 'flex items-center justify-between p-2 rounded-lg bg-surface-850/60 border border-slate-800 text-xs';
    item.innerHTML = `
      <div class="flex items-center space-x-2 truncate">
        <span class="w-2 h-2 rounded-full bg-indigo-400"></span>
        <span class="font-medium text-slate-200 truncate">${a.app_name}</span>
      </div>
      <div class="flex items-center space-x-2 flex-shrink-0">
        <span class="text-slate-400">${formatSeconds(a.duration_sec)}</span>
        <span class="font-semibold text-indigo-400 w-12 text-right">${a.percentage}%</span>
      </div>
    `;
    listEl.appendChild(item);
  });

  // Donut Chart
  const ctx = document.getElementById('appsChart').getContext('2d');
  const labels = apps.slice(0, 6).map(a => a.app_name);
  const dataVals = apps.slice(0, 6).map(a => Math.round(a.duration_sec / 60)); // in minutes

  const palette = ['#6366f1', '#38bdf8', '#34d399', '#f43f5e', '#a855f7', '#f59e0b'];

  if (appsChart) appsChart.destroy();
  appsChart = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: labels,
      datasets: [{
        data: dataVals,
        backgroundColor: palette,
        borderColor: '#0f172a',
        borderWidth: 2
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'right',
          labels: { color: '#94a3b8', font: { size: 10 } }
        },
        tooltip: {
          callbacks: {
            label: (ctx) => ` ${ctx.label}: ${ctx.raw} mins`
          }
        }
      },
      cutout: '65%'
    }
  });
}

function renderTabsChart(tabs) {
  const listEl = document.getElementById('tabsList');
  const noMsg = document.getElementById('noTabsMsg');
  listEl.innerHTML = '';

  if (!tabs || tabs.length === 0) {
    noMsg.classList.remove('hidden');
    if (tabsChart) tabsChart.destroy();
    return;
  }
  noMsg.classList.add('hidden');

  tabs.slice(0, 10).forEach(t => {
    const item = document.createElement('div');
    item.className = 'flex items-center justify-between p-2 rounded-lg bg-surface-850/60 border border-slate-800 text-xs';
    item.innerHTML = `
      <div class="truncate mr-2">
        <div class="font-medium text-slate-200 truncate" title="${t.title}">${t.title}</div>
        <div class="text-[10px] text-sky-400 font-mono">${t.domain || 'web'}</div>
      </div>
      <div class="flex-shrink-0 text-slate-400 font-medium">
        ${formatSeconds(t.duration_sec)}
      </div>
    `;
    listEl.appendChild(item);
  });

  // Horizontal Bar Chart
  const ctx = document.getElementById('tabsChart').getContext('2d');
  const labels = tabs.slice(0, 5).map(t => (t.title.length > 25 ? t.title.substring(0, 22) + '...' : t.title));
  const dataVals = tabs.slice(0, 5).map(t => Math.round(t.duration_sec / 60));

  if (tabsChart) tabsChart.destroy();
  tabsChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Minutes on Tab',
        data: dataVals,
        backgroundColor: '#0284c7',
        borderRadius: 4
      }]
    },
    options: {
      indexAxis: 'y',
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: {
          ticks: { color: '#64748b', font: { size: 10 } },
          grid: { color: '#1e293b' }
        },
        y: {
          ticks: { color: '#94a3b8', font: { size: 10 } },
          grid: { display: false }
        }
      },
      plugins: {
        legend: { display: false }
      }
    }
  });
}

function renderHourlyChart(hourly) {
  if (!hourly) return;
  const ctx = document.getElementById('hourlyChart').getContext('2d');

  if (hourlyChart) hourlyChart.destroy();
  hourlyChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: hourly.hours,
      datasets: [
        {
          label: 'Active Work (min)',
          data: hourly.active_min,
          backgroundColor: '#6366f1',
          stack: 'combined'
        },
        {
          label: 'Calls (min)',
          data: hourly.call_min,
          backgroundColor: '#f43f5e',
          stack: 'combined'
        },
        {
          label: 'Idle / Break (min)',
          data: hourly.idle_min,
          backgroundColor: '#334155',
          stack: 'combined'
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      scales: {
        x: {
          ticks: { color: '#64748b', font: { size: 9 }, maxRotation: 0 },
          grid: { display: false }
        },
        y: {
          ticks: { color: '#64748b', font: { size: 9 } },
          grid: { color: '#1e293b' },
          max: 60
        }
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => ` ${ctx.dataset.label}: ${ctx.raw} mins`
          }
        }
      }
    }
  });
}

// --- TIMELINE & ACTIVITY EDITOR ---

async function loadTimeline() {
  const container = document.getElementById('timelineContainer');
  try {
    const res = await fetch(`/api/timeline?date=${currentDate}`);
    const data = await res.json();

    if (!data || data.length === 0) {
      container.innerHTML = `
        <div class="bg-surface-900 border border-slate-800 rounded-2xl p-12 text-center">
          <i data-lucide="inbox" class="w-10 h-10 text-slate-600 mx-auto mb-2"></i>
          <p class="text-sm text-slate-400 font-medium">No activity recorded for ${currentDate}</p>
          <p class="text-xs text-slate-600 mt-1">Activities are automatically recorded as you use your computer.</p>
        </div>
      `;
      lucide.createIcons();
      return;
    }

    container.innerHTML = '';
    data.slice().reverse().forEach(act => {
      const card = document.createElement('div');
      card.className = `bg-surface-900 border rounded-2xl p-4 transition hover:border-slate-700 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-3 ${act.is_call ? 'border-rose-900/60 bg-rose-950/10' : act.is_idle ? 'border-slate-800/60 opacity-60' : 'border-slate-800'}`;

      const sTime = formatTimeOnly(act.start_time);
      const eTime = formatTimeOnly(act.end_time);
      const dur = formatSeconds(act.duration_sec);

      card.innerHTML = `
        <div class="flex items-start space-x-3 flex-1 min-w-0">
          <div class="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 ${act.is_call ? 'bg-rose-500/20 text-rose-400' : act.is_idle ? 'bg-amber-500/10 text-amber-400' : 'bg-indigo-500/10 text-indigo-400'}">
            <i data-lucide="${act.is_call ? 'phone-call' : act.is_idle ? 'coffee' : 'monitor'}" class="w-5 h-5"></i>
          </div>

          <div class="min-w-0 flex-1">
            <div class="flex flex-wrap items-center gap-2">
              <span class="font-bold text-sm text-white">${act.app_name}</span>
              ${getCategoryBadge(act.category)}
              ${act.task_title ? `<span class="px-2 py-0.5 text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/40 rounded flex items-center gap-1"><i data-lucide="target" class="w-3 h-3 text-amber-400"></i> ${act.task_title}</span>` : ''}
              ${act.active_folder || act.project_name ? `<span class="px-2 py-0.5 text-[10px] font-mono bg-purple-950/50 text-purple-300 border border-purple-800/40 rounded flex items-center gap-1"><i data-lucide="folder" class="w-3 h-3"></i> ${act.active_folder || act.project_name}</span>` : ''}
              ${act.is_manual ? '<span class="px-2 py-0.5 text-[10px] font-bold bg-slate-800 text-slate-400 rounded">MANUAL</span>' : ''}
              <span class="text-xs text-slate-400">${sTime} – ${eTime} (${dur})</span>
            </div>

            <div class="text-xs text-slate-300 font-mono mt-1 truncate" title="${act.window_title}">
              ${act.tab_title ? `🌐 <span class="text-sky-300 font-medium">${act.tab_title}</span> <span class="text-slate-500">(${act.domain})</span>` : act.window_title || 'No active title'}
            </div>

            ${act.active_url ? `
              <div class="text-[11px] text-sky-400 font-mono mt-0.5 truncate">
                <span class="text-slate-500">URL:</span> <span class="text-sky-300/90">${act.active_url}</span>
              </div>
            ` : ''}

            ${(() => {
              try {
                const parsedTabs = JSON.parse(act.open_tabs_json || '[]');
                if (parsedTabs && parsedTabs.length > 0) {
                  return `
                    <div class="mt-1.5 flex flex-wrap gap-1 items-center">
                      <span class="text-[10px] text-slate-500 flex items-center gap-1"><i data-lucide="layers" class="w-3 h-3 text-sky-400"></i> Open Tabs (${parsedTabs.length}):</span>
                      ${parsedTabs.slice(0, 3).map(t => `<span class="text-[10px] bg-sky-950/40 text-sky-300 border border-sky-800/30 px-1.5 py-0.5 rounded truncate max-w-[200px]" title="${t}">${t}</span>`).join('')}
                      ${parsedTabs.length > 3 ? `<span class="text-[10px] text-slate-500 font-bold">+${parsedTabs.length - 3} more</span>` : ''}
                    </div>
                  `;
                }
              } catch(e) {}
              return '';
            })()}

            ${act.intent_why ? `
              <div class="mt-2 text-xs bg-indigo-950/40 border border-indigo-800/40 rounded-lg px-2.5 py-1 text-indigo-200 flex items-center gap-1.5 inline-flex max-w-full truncate">
                <i data-lucide="target" class="w-3.5 h-3.5 text-indigo-400 flex-shrink-0"></i>
                <span class="font-medium flex-shrink-0">Why:</span>
                <span class="truncate">${act.intent_why}</span>
              </div>
            ` : ''}

            ${act.task_remarks ? `
              <div class="mt-2 text-xs bg-amber-950/40 border border-amber-800/40 rounded-lg px-2.5 py-1.5 text-amber-200 flex items-start gap-1.5 max-w-full">
                <i data-lucide="file-check-2" class="w-3.5 h-3.5 text-amber-400 flex-shrink-0 mt-0.5"></i>
                <div>
                  <span class="font-bold text-amber-300">Deliverable Remarks:</span>
                  <span>${act.task_remarks}</span>
                  ${act.task_deliverable ? `<span class="block text-[11px] text-amber-400/80 font-mono mt-0.5">Deliverable: ${act.task_deliverable}</span>` : ''}
                </div>
              </div>
            ` : ''}

            ${act.notes && !act.task_remarks ? `
              <p class="mt-1 text-xs text-slate-400 italic">Notes: ${act.notes}</p>
            ` : ''}
          </div>
        </div>

        <div class="flex items-center space-x-2 flex-shrink-0 self-end md:self-center">
          <button onclick="openEditActivityModal(${act.id})" class="px-3 py-1.5 bg-surface-850 hover:bg-surface-800 border border-slate-700 text-slate-300 hover:text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 transition">
            <i data-lucide="edit-2" class="w-3.5 h-3.5"></i>
            Edit
          </button>
        </div>
      `;

      container.appendChild(card);
    });

    lucide.createIcons();

  } catch (e) {
    console.error('Failed to load timeline:', e);
  }
}

window.openEditActivityModal = async function(id) {
  try {
    const res = await fetch(`/api/timeline?date=${currentDate}`);
    const list = await res.json();
    const item = list.find(a => a.id === id);
    if (!item) return;

    document.getElementById('editActId').value = item.id;
    document.getElementById('editActAppLabel').textContent = `${item.app_name} (${item.window_title})`;
    document.getElementById('editActCategory').value = item.category || 'General';
    document.getElementById('editActWhy').value = item.intent_why || '';
    document.getElementById('editActNotes').value = item.notes || '';

    openModal('editActivityModal');
  } catch (e) {
    alert('Error loading activity: ' + e);
  }
};

// --- CALLS & REASONS MANAGER ---

async function loadCalls() {
  const container = document.getElementById('callsContainer');
  try {
    const res = await fetch(`/api/calls?date=${currentDate}`);
    const calls = await res.json();

    if (!calls || calls.length === 0) {
      container.innerHTML = `
        <div class="col-span-2 bg-surface-900 border border-slate-800 rounded-2xl p-12 text-center">
          <i data-lucide="phone-off" class="w-10 h-10 text-slate-600 mx-auto mb-2"></i>
          <p class="text-sm text-slate-400 font-medium">No calls logged for ${currentDate}</p>
          <p class="text-xs text-slate-600 mt-1">Use the "Start Call" button at the top whenever you're in a meeting or call.</p>
        </div>
      `;
      lucide.createIcons();
      return;
    }

    container.innerHTML = '';
    calls.forEach(c => {
      const card = document.createElement('div');
      card.className = 'bg-surface-900 border border-slate-800 rounded-2xl p-5 shadow-sm space-y-3 hover:border-slate-700 transition flex flex-col justify-between';

      const sTime = formatTimeOnly(c.start_time);
      const eTime = formatTimeOnly(c.end_time);
      const dur = formatSeconds(c.duration_sec);

      card.innerHTML = `
        <div>
          <div class="flex items-center justify-between">
            <div class="flex items-center space-x-2">
              <span class="px-2 py-0.5 text-[10px] font-bold rounded bg-rose-500/20 text-rose-300 border border-rose-500/30">
                ${c.platform || 'Phone'}
              </span>
              <span class="text-xs text-slate-400">${sTime} – ${eTime || 'Active'}</span>
            </div>
            <span class="text-xs font-bold text-rose-400 bg-rose-950/60 px-2 py-0.5 rounded border border-rose-800/40">
              ${dur}
            </span>
          </div>

          <h3 class="text-base font-bold text-white mt-2">${c.contact_name || 'Meeting / Discussion'}</h3>

          <div class="mt-2.5 p-3 rounded-xl bg-surface-850 border border-slate-800/80 space-y-2">
            <div class="text-xs text-slate-300">
              <span class="text-slate-500 font-medium">Reason for call:</span>
              <span class="text-slate-100 font-semibold">${c.reason_why || '<span class="italic text-slate-500">No reason specified yet</span>'}</span>
            </div>
            ${c.outcome ? `
              <div class="text-xs text-emerald-400">
                <span class="text-emerald-500/70 font-medium">Outcome:</span>
                <span>${c.outcome}</span>
              </div>
            ` : ''}
            ${c.notes ? `
              <div class="text-xs text-rose-200 bg-rose-950/40 border border-rose-900/40 p-2.5 rounded-lg mt-1.5">
                <span class="text-rose-300 font-bold block mb-0.5 flex items-center gap-1">
                  <i data-lucide="file-text" class="w-3 h-3 text-rose-400"></i> Remarks after call:
                </span>
                <span class="text-slate-100 font-medium leading-relaxed">${c.notes}</span>
              </div>
            ` : ''}
          </div>
        </div>

        <div class="pt-2 border-t border-slate-800 flex justify-end">
          <button onclick="openEditCallModal(${c.id})" class="px-3 py-1.5 bg-surface-850 hover:bg-surface-800 border border-slate-700 text-slate-300 hover:text-white rounded-xl text-xs font-semibold flex items-center gap-1.5 transition">
            <i data-lucide="edit-3" class="w-3.5 h-3.5 text-rose-400"></i>
            Edit Reason & Details
          </button>
        </div>
      `;

      container.appendChild(card);
    });

    lucide.createIcons();

  } catch (e) {
    console.error('Failed to load calls:', e);
  }
}

window.openEditCallModal = async function(id) {
  try {
    const res = await fetch(`/api/calls?date=${currentDate}`);
    const calls = await res.json();
    const call = calls.find(c => c.id === id);
    if (!call) return;

    document.getElementById('editCallId').value = call.id;
    document.getElementById('editCallContact').value = call.contact_name || '';
    document.getElementById('editCallPlatform').value = call.platform || 'Phone';
    document.getElementById('editCallReason').value = call.reason_why || '';
    document.getElementById('editCallNotes').value = call.notes || '';
    document.getElementById('editCallOutcome').value = call.outcome || '';

    openModal('editCallModal');
  } catch (e) {
    alert('Error loading call details: ' + e);
  }
};

// --- PROOF OF WORK REPORT ---

async function loadProofReport() {
  const el = document.getElementById('reportPreview');
  try {
    const res = await fetch(`/api/report/standup?date=${currentDate}`);
    const data = await res.json();
    el.textContent = data.markdown;
  } catch (e) {
    el.textContent = 'Error loading proof of work report: ' + e;
  }
}
