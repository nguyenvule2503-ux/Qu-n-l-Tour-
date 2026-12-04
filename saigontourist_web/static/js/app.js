const state = {
  currentView: 'home',
  customers: [],
  tours: [],
  bookings: [],
  notifications: [],
  stats: {},
  heroCategory: '',
  listPage: 1,
  pageSize: 7,
  selectedDeleteMaKh: null,
  mgmtTab: 'all',
};

const VIEW_TITLES = {
  home: 'Trang chủ & Tổng quan',
  list: 'Danh sách & Tìm kiếm khách hàng',
  add: 'Nhập khách hàng mới',
  edit: 'Cập nhật thông tin khách hàng',
  delete: 'Xóa khách hàng',
  management: 'Quản trị thông tin khách hàng',
  settings: 'Cài đặt hệ thống & Danh mục Tour',
};

function esc(str) {
  return String(str ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

function formatVnd(amount) {
  return `${Number(amount || 0).toLocaleString('vi-VN')} đ`;
}

function showToast(message, type = 'success') {
  const container = document.getElementById('toastContainer');
  const el = document.createElement('div');
  el.className = `toast ${type}`;
  el.textContent = message;
  container.appendChild(el);
  setTimeout(() => {
    el.style.opacity = '0';
    el.style.transition = 'opacity 0.25s ease';
    setTimeout(() => el.remove(), 250);
  }, 3200);
}

async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  if (res.status === 401) {
    window.location.href = '/login';
    throw new Error('Unauthorized');
  }
  const data = await res.json();
  if (!res.ok || data.ok === false) {
    const err = new Error(data.message || 'Có lỗi xảy ra');
    err.payload = data;
    throw err;
  }
  return data;
}

function openModal(id) {
  document.getElementById(id).classList.add('open');
}

function closeModal(id) {
  document.getElementById(id).classList.remove('open');
}
window.closeModal = closeModal;

function switchView(viewName, opts = {}) {
  if (!VIEW_TITLES[viewName]) return;
  state.currentView = viewName;

  document.querySelectorAll('.view-section').forEach((sec) => {
    sec.classList.toggle('active', sec.id === `view-${viewName}`);
  });
  document.querySelectorAll('#sidebarNav .nav-item').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.view === viewName);
  });
  document.getElementById('topbarTitle').textContent = VIEW_TITLES[viewName];
  document.getElementById('sidebar').classList.remove('open');

  if (viewName === 'home') loadOverview();
  if (viewName === 'list') loadCustomers();
  if (viewName === 'add') prepareAddForm(opts.maTour || '');
  if (viewName === 'edit') prepareEditView(opts.maKh || '');
  if (viewName === 'delete') prepareDeleteView(opts.maKh || '');
  if (viewName === 'management') loadManagement();
  if (viewName === 'settings') loadSettings();
}

// ==================== LOADERS ====================

async function loadOverview() {
  try {
    const data = await apiFetch('/api/overview');
    state.stats = data.stats;
    state.tours = data.tours;
    renderOverview();
    populateTourSelects();
  } catch (err) {
    if (err.message !== 'Unauthorized') showToast(err.message, 'error');
  }
}

function renderOverview() {
  const s = state.stats;
  document.getElementById('kpiTotalCustomers').textContent = Number(s.tong_khach_hang || 0).toLocaleString('vi-VN');
  document.getElementById('kpiTotalTours').textContent = Number(s.tong_tour || 0).toLocaleString('vi-VN');
  document.getElementById('kpiUpcomingTours').textContent = Number(s.tour_sap_khoi_hanh || 0).toLocaleString('vi-VN');
  document.getElementById('kpiRevenue').textContent = formatVnd(s.tong_doanh_thu);
  document.getElementById('kpiCollected').textContent = formatVnd(s.da_thu);

  const filteredTours = state.heroCategory
    ? state.tours.filter((t) => t.loai_tour === state.heroCategory)
    : state.tours;

  const heading = state.heroCategory ? `Danh mục: ${state.heroCategory}` : 'Danh mục Tour nổi bật';
  document.getElementById('homeToursHeading').textContent = heading;

  const grid = document.getElementById('homeTourCards');
  if (!filteredTours.length) {
    grid.innerHTML = '<div class="card empty-state" style="grid-column:1/-1;">Chưa có tour nào trong phân loại này.</div>';
    return;
  }

  grid.innerHTML = filteredTours.map((t) => {
    const badgeClass = t.trang_thai === 'Sắp khởi hành' ? 'pill-amber' : 'pill-mint';
    const conCho = Math.max(0, Number(t.so_cho_toi_da || 0) - Number(t.da_dat || 0));
    return `
      <div class="tour-card">
        <div>
          <div class="tour-card-top">
            <span class="tour-code">${esc(t.ma_tour)} · ${esc(t.loai_tour)}</span>
            <span class="pill ${badgeClass}">${esc(t.trang_thai)}</span>
          </div>
          <h4>${esc(t.ten_tour)}</h4>
          <p>${esc(t.mo_ta || 'Hành trình trải nghiệm đẳng cấp cùng Saigontourist.')}</p>
        </div>
        <div>
          <div class="tour-meta">
            <span>Khởi hành: <strong>${esc(t.ngay_khoi_hanh)}</strong></span>
            <span>Thời lượng: <strong>${esc(t.so_ngay)}</strong></span>
            <span>Còn <strong>${conCho}</strong>/${esc(t.so_cho_toi_da)} chỗ</span>
          </div>
          <div class="tour-card-footer">
            <span class="tour-price">${formatVnd(t.gia_tour)}</span>
            <button type="button" class="btn btn-blue btn-sm" onclick="switchView('add', { maTour: '${esc(t.ma_tour)}' })">
              Đăng ký khách
            </button>
          </div>
        </div>
      </div>
    `;
  }).join('');
}

function populateTourSelects() {
  const filterSel = document.getElementById('listTourFilter');
  const addSel = document.getElementById('addTour');
  const editSel = document.getElementById('editTour');
  const modalSel = document.getElementById('bookingTourSelect');

  const options = state.tours.map(
    (t) => `<option value="${esc(t.ma_tour)}">${esc(t.ten_tour)} (${formatVnd(t.gia_tour)})</option>`
  ).join('');

  const currentFilter = filterSel.value;
  filterSel.innerHTML = `<option value="">Tất cả tour</option>` + state.tours.map(
    (t) => `<option value="${esc(t.ma_tour)}">${esc(t.ten_tour)}</option>`
  ).join('');
  filterSel.value = currentFilter;

  addSel.innerHTML = `<option value="">-- Chưa đăng ký tour --</option>${options}`;
  editSel.innerHTML = `<option value="">-- Giữ nguyên / Chưa chọn --</option>${options}`;
  modalSel.innerHTML = options;
}

async function loadCustomers() {
  const q = document.getElementById('listSearchInput').value.trim();
  const maTour = document.getElementById('listTourFilter').value;
  const params = new URLSearchParams();
  if (q) params.set('q', q);
  if (maTour) params.set('ma_tour', maTour);

  document.getElementById('exportExcelBtn').href = `/api/customers/export?${params.toString()}`;

  try {
    const [custData, tourData] = await Promise.all([
      apiFetch(`/api/customers?${params.toString()}`),
      state.tours.length ? Promise.resolve({ tours: state.tours }) : apiFetch('/api/tours'),
    ]);
    state.customers = custData.customers;
    state.tours = tourData.tours;
    populateTourSelects();
    document.getElementById('listTourFilter').value = maTour;
    renderCustomersTable();
  } catch (err) {
    if (err.message !== 'Unauthorized') showToast(err.message, 'error');
  }
}

function renderCustomersTable() {
  const tbody = document.getElementById('customersTableBody');
  const total = state.customers.length;
  const totalPages = Math.max(1, Math.ceil(total / state.pageSize));
  if (state.listPage > totalPages) state.listPage = totalPages;

  const start = (state.listPage - 1) * state.pageSize;
  const pageItems = state.customers.slice(start, start + state.pageSize);

  if (!pageItems.length) {
    tbody.innerHTML = '<tr><td colspan="6" class="empty-state">Không tìm thấy khách hàng nào phù hợp.</td></tr>';
  } else {
    tbody.innerHTML = pageItems.map((c) => `
      <tr>
        <td class="code-badge">${esc(c.ma_kh)}</td>
        <td><strong>${esc(c.ho_ten)}</strong></td>
        <td>${esc(c.email)}</td>
        <td>${esc(c.sdt)}</td>
        <td><span class="pill ${c.ma_tour ? 'pill-mint' : 'pill-sky'}">${esc(c.ten_tour)}</span></td>
        <td style="text-align:center;">
          <div class="action-btns">
            <button type="button" class="icon-action-btn edit" title="Cập nhật" onclick="switchView('edit', { maKh: '${esc(c.ma_kh)}' })">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 1 1 3 3L7 19l-4 1 1-4Z"/></svg>
            </button>
            <button type="button" class="icon-action-btn delete" title="Xóa" onclick="switchView('delete', { maKh: '${esc(c.ma_kh)}' })">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  }

  renderPagination(totalPages);
}

function renderPagination(totalPages) {
  const container = document.getElementById('listPagination');
  let html = `<button class="page-btn" ${state.listPage === 1 ? 'disabled' : ''} onclick="goListPage(${state.listPage - 1})">&lt;</button>`;
  for (let p = 1; p <= totalPages; p++) {
    html += `<button class="page-btn ${p === state.listPage ? 'active' : ''}" onclick="goListPage(${p})">${p}</button>`;
  }
  html += `<button class="page-btn" ${state.listPage === totalPages ? 'disabled' : ''} onclick="goListPage(${state.listPage + 1})">&gt;</button>`;
  container.innerHTML = html;
}

window.goListPage = function (p) {
  state.listPage = p;
  renderCustomersTable();
};

// ==================== ADD CUSTOMER ====================

async function prepareAddForm(preselectedTour = '') {
  clearFormErrors('addCustomerForm');
  if (!state.tours.length) {
    const t = await apiFetch('/api/tours');
    state.tours = t.tours;
    populateTourSelects();
  }
  await fillNextCustomerCode();
  if (preselectedTour) {
    document.getElementById('addTour').value = preselectedTour;
  }
}

async function fillNextCustomerCode() {
  try {
    const data = await apiFetch('/api/customers/next-code');
    document.getElementById('addMaKh').value = data.next_code;
  } catch (_) {}
}

function clearFormErrors(formId) {
  document.querySelectorAll(`#${formId} .field-error`).forEach((el) => { el.textContent = ''; });
}

function showFormErrors(formId, errors = {}) {
  clearFormErrors(formId);
  Object.entries(errors).forEach(([field, msg]) => {
    const target = document.querySelector(`#${formId} .field-error[data-err="${field}"]`);
    if (target) target.textContent = msg;
  });
}

// ==================== EDIT CUSTOMER ====================

async function prepareEditView(maKh = '') {
  clearFormErrors('editCustomerForm');
  const [custData, tourData] = await Promise.all([
    apiFetch('/api/customers'),
    apiFetch('/api/tours'),
  ]);
  state.customers = custData.customers;
  state.tours = tourData.tours;
  populateTourSelects();

  const sel = document.getElementById('editSelector');
  if (!state.customers.length) {
    sel.innerHTML = '<option value="">Chưa có khách hàng nào</option>';
    document.getElementById('editCustomerForm').reset();
    return;
  }

  sel.innerHTML = state.customers.map(
    (c) => `<option value="${esc(c.ma_kh)}">${esc(c.ma_kh)} – ${esc(c.ho_ten)}</option>`
  ).join('');

  const targetCode = maKh && state.customers.some((c) => c.ma_kh === maKh)
    ? maKh
    : state.customers[0].ma_kh;
  sel.value = targetCode;
  fillEditForm(targetCode);
}

function fillEditForm(maKh) {
  const c = state.customers.find((item) => item.ma_kh === maKh);
  if (!c) return;
  document.getElementById('editMaKh').value = c.ma_kh;
  document.getElementById('editHoTen').value = c.ho_ten;
  document.getElementById('editNgaySinh').value = c.ngay_sinh;
  document.getElementById('editGioiTinh').value = c.gioi_tinh;
  document.getElementById('editEmail').value = c.email;
  document.getElementById('editSdt').value = c.sdt;
  document.getElementById('editDiaChi').value = c.dia_chi;
  document.getElementById('editTour').value = c.ma_tour || '';
  document.getElementById('editGhiChu').value = c.ghi_chu || '';
}

// ==================== DELETE CUSTOMER ====================

async function prepareDeleteView(preselectMaKh = '') {
  const data = await apiFetch('/api/customers');
  state.customers = data.customers;
  if (preselectMaKh && state.customers.some((c) => c.ma_kh === preselectMaKh)) {
    state.selectedDeleteMaKh = preselectMaKh;
  } else if (state.customers.length && !state.customers.some((c) => c.ma_kh === state.selectedDeleteMaKh)) {
    state.selectedDeleteMaKh = state.customers[0].ma_kh;
  } else if (!state.customers.length) {
    state.selectedDeleteMaKh = null;
  }
  renderDeleteList();
  renderDeleteDetail();
}

function renderDeleteList() {
  const kw = document.getElementById('deleteSearchInput').value.trim().toLowerCase();
  const filtered = state.customers.filter((c) =>
    !kw ||
    c.ma_kh.toLowerCase().includes(kw) ||
    c.ho_ten.toLowerCase().includes(kw) ||
    c.sdt.toLowerCase().includes(kw) ||
    (c.ten_tour || '').toLowerCase().includes(kw)
  );
  const tbody = document.getElementById('deleteTableBody');
  if (!filtered.length) {
    tbody.innerHTML = '<tr><td colspan="5" class="empty-state">Không có khách hàng phù hợp.</td></tr>';
    return;
  }
  tbody.innerHTML = filtered.map((c) => {
    const selected = c.ma_kh === state.selectedDeleteMaKh;
    return `
      <tr class="selectable-row ${selected ? 'selected' : ''}" onclick="selectCustomerToDelete('${esc(c.ma_kh)}')">
        <td><input type="checkbox" ${selected ? 'checked' : ''} aria-label="Chọn ${esc(c.ma_kh)}" /></td>
        <td class="code-badge">${esc(c.ma_kh)}</td>
        <td><strong>${esc(c.ho_ten)}</strong></td>
        <td>${esc(c.sdt)}</td>
        <td>${esc(c.email)}</td>
      </tr>
    `;
  }).join('');
}

window.selectCustomerToDelete = function (maKh) {
  state.selectedDeleteMaKh = maKh;
  renderDeleteList();
  renderDeleteDetail();
};

function renderDeleteDetail() {
  const c = state.customers.find((item) => item.ma_kh === state.selectedDeleteMaKh);
  const emptyEl = document.getElementById('deleteDetailEmpty');
  const contentEl = document.getElementById('deleteDetailContent');
  if (!c) {
    emptyEl.style.display = 'block';
    contentEl.style.display = 'none';
    return;
  }
  emptyEl.style.display = 'none';
  contentEl.style.display = 'block';
  document.getElementById('delMaKh').textContent = c.ma_kh;
  document.getElementById('delHoTen').textContent = c.ho_ten;
  document.getElementById('delSdt').textContent = c.sdt;
  document.getElementById('delEmail').textContent = c.email;
  document.getElementById('delTour').textContent = c.ten_tour || 'Chưa đăng ký tour';
}

// ==================== MANAGEMENT VIEW (SCREEN 7) ====================

async function loadManagement() {
  try {
    const [mgmt, cust, tours] = await Promise.all([
      apiFetch('/api/management'),
      apiFetch('/api/customers'),
      apiFetch('/api/tours'),
    ]);
    state.bookings = mgmt.bookings;
    state.notifications = mgmt.notifications;
    state.customers = cust.customers;
    state.tours = tours.tours;
    populateTourSelects();
    renderManagement();
  } catch (err) {
    if (err.message !== 'Unauthorized') showToast(err.message, 'error');
  }
}

function renderManagement() {
  const unreadCount = state.notifications.filter((n) => !n.da_doc).length;
  document.getElementById('topbarNotifDot').style.display = unreadCount > 0 ? 'block' : 'none';

  // Visibility by sub-tab
  const tab = state.mgmtTab;
  const histCard = document.getElementById('mgmtHistoryCard');
  const remCard = document.getElementById('mgmtRemindersCard');
  const payCard = document.getElementById('mgmtPaymentsCard');
  const topGrid = document.getElementById('mgmtTopGrid');

  histCard.style.display = (tab === 'all' || tab === 'history') ? 'block' : 'none';
  remCard.style.display = (tab === 'all' || tab === 'reminders') ? 'block' : 'none';
  payCard.style.display = (tab === 'all' || tab === 'payments') ? 'block' : 'none';
  topGrid.style.gridTemplateColumns = (tab === 'history' || tab === 'reminders') ? '1fr' : '';

  // History table
  const hBody = document.getElementById('bookingsHistoryBody');
  if (!state.bookings.length) {
    hBody.innerHTML = '<tr><td colspan="5" class="empty-state">Chưa có lịch sử đăng ký tour.</td></tr>';
  } else {
    hBody.innerHTML = state.bookings.map((b) => {
      let pillClass = 'pill-sky';
      if (b.trang_thai_tour === 'Đã hoàn thành') pillClass = 'pill-mint';
      else if (b.trang_thai_tour === 'Chờ khởi hành') pillClass = 'pill-rose';
      return `
        <tr>
          <td class="code-badge nowrap">${esc(b.ma_kh)}</td>
          <td><strong>${esc(b.ho_ten)}</strong></td>
          <td>${esc(b.ten_tour)}</td>
          <td class="nowrap">${esc(b.ngay_dang_ky)}</td>
          <td class="nowrap"><span class="pill ${pillClass}">${esc(b.trang_thai_tour)}</span></td>
        </tr>
      `;
    }).join('');
  }

  // Notifications
  const nList = document.getElementById('notificationsList');
  if (!state.notifications.length) {
    nList.innerHTML = '<div class="empty-state">Chưa có nhắc việc nào.</div>';
  } else {
    nList.innerHTML = state.notifications.map((n) => `
      <div class="notif-item ${n.da_doc ? 'read' : ''}">
        <div class="notif-icon">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M21 16v-2l-8-5V3.5c0-.83-.67-1.5-1.5-1.5S10 2.67 10 3.5V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5l8 2.5z"/></svg>
        </div>
        <div class="notif-body">
          ${esc(n.tieu_de)}
          <small>${esc(n.ngay_tao)} · ${n.da_doc ? 'Đã xem' : 'Chưa đọc'}</small>
        </div>
        <div style="display:flex;gap:6px;flex-shrink:0;">
          ${!n.da_doc ? `<button class="btn btn-outline btn-sm" style="padding:5px 9px;font-size:0.74rem;" onclick="markNotifRead(${n.id})">Đã xem</button>` : ''}
          <button class="icon-action-btn delete" style="width:30px;height:30px;" title="Xóa" onclick="deleteNotif(${n.id})">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
          </button>
        </div>
      </div>
    `).join('');
  }

  // Payments table
  const pBody = document.getElementById('paymentsTableBody');
  if (!state.bookings.length) {
    pBody.innerHTML = '<tr><td colspan="8" class="empty-state">Chưa có dữ liệu thanh toán.</td></tr>';
  } else {
    pBody.innerHTML = state.bookings.map((b) => {
      const done = b.con_no <= 0;
      return `
        <tr>
          <td class="code-badge nowrap">${esc(b.ma_kh)}</td>
          <td class="nowrap"><strong>${esc(b.ho_ten)}</strong></td>
          <td>${esc(b.ten_tour)}</td>
          <td class="nowrap"><strong>${formatVnd(b.tong_tien)}</strong></td>
          <td class="nowrap">${formatVnd(b.da_thanh_toan)}</td>
          <td class="nowrap" style="color:${done ? 'var(--success-text)' : 'var(--danger-text)'};font-weight:700;">${formatVnd(b.con_no)}</td>
          <td class="nowrap"><span class="pill ${done ? 'pill-mint' : 'pill-rose'}">${esc(b.trang_thai_thanh_toan)}</span></td>
          <td class="nowrap">
            <button type="button" class="btn btn-outline btn-sm" onclick="openPaymentModal(${b.id})">Cập nhật</button>
          </td>
        </tr>
      `;
    }).join('');
  }
}

window.markNotifRead = async function (id) {
  await apiFetch(`/api/notifications/${id}/read`, { method: 'PATCH' });
  loadManagement();
};

window.deleteNotif = async function (id) {
  await apiFetch(`/api/notifications/${id}`, { method: 'DELETE' });
  loadManagement();
};

window.openPaymentModal = function (bookingId) {
  const b = state.bookings.find((item) => item.id === bookingId);
  if (!b) return;
  document.getElementById('payBookingId').value = b.id;
  document.getElementById('payModalDesc').textContent =
    `${b.ma_kh} – ${b.ho_ten} | Tour: ${b.ten_tour} | Tổng tiền: ${formatVnd(b.tong_tien)}`;
  document.getElementById('payAmountInput').value = b.da_thanh_toan;
  document.getElementById('payAmountInput').max = b.tong_tien;
  document.getElementById('payStatusSelect').value = b.trang_thai_tour;
  openModal('paymentModal');
};

// ==================== SETTINGS VIEW ====================

async function loadSettings() {
  try {
    const data = await apiFetch('/api/tours');
    state.tours = data.tours;
    populateTourSelects();
    const tbody = document.getElementById('settingsToursBody');
    tbody.innerHTML = state.tours.map((t) => `
      <tr>
        <td class="code-badge">${esc(t.ma_tour)}</td>
        <td><strong>${esc(t.ten_tour)}</strong></td>
        <td>${esc(t.loai_tour)}</td>
        <td>${esc(t.ngay_khoi_hanh)} (${esc(t.so_ngay)})</td>
        <td>${formatVnd(t.gia_tour)}</td>
        <td>
          <button type="button" class="icon-action-btn delete" title="Xóa tour" onclick="deleteTour('${esc(t.ma_tour)}')">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14H6L5 6"/></svg>
          </button>
        </td>
      </tr>
    `).join('');
  } catch (err) {
    if (err.message !== 'Unauthorized') showToast(err.message, 'error');
  }
}

window.deleteTour = async function (maTour) {
  try {
    const res = await apiFetch(`/api/tours/${encodeURIComponent(maTour)}`, { method: 'DELETE' });
    showToast(res.message);
    loadSettings();
  } catch (err) {
    showToast(err.message, 'error');
  }
};

// ==================== EVENT LISTENERS ====================

document.addEventListener('DOMContentLoaded', () => {
  // Sidebar & quick navigation
  document.querySelectorAll('#sidebarNav .nav-item').forEach((btn) => {
    btn.addEventListener('click', () => switchView(btn.dataset.view));
  });
  document.querySelectorAll('[data-goto]').forEach((el) => {
    el.addEventListener('click', () => switchView(el.dataset.goto));
  });

  document.getElementById('mobileMenuBtn').addEventListener('click', () => {
    document.getElementById('sidebar').classList.toggle('open');
  });

  document.getElementById('topbarBellBtn').addEventListener('click', () => {
    state.mgmtTab = 'reminders';
    switchView('management');
    document.querySelectorAll('#mgmtTabs .mgmt-tab').forEach((t) => {
      t.classList.toggle('active', t.dataset.tab === 'reminders');
    });
  });

  // Home category tabs & explore CTA
  document.querySelectorAll('#heroCategoryTabs .hero-tab-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#heroCategoryTabs .hero-tab-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      state.heroCategory = btn.dataset.cat;
      renderOverview();
    });
  });

  document.getElementById('heroExploreBtn').addEventListener('click', () => switchView('list'));

  // Customer List search & filter
  document.getElementById('listSearchBtn').addEventListener('click', () => {
    state.listPage = 1;
    loadCustomers();
  });
  document.getElementById('listSearchInput').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      state.listPage = 1;
      loadCustomers();
    }
  });
  document.getElementById('listTourFilter').addEventListener('change', () => {
    state.listPage = 1;
    loadCustomers();
  });

  // Add Customer form
  document.getElementById('suggestCodeBtn').addEventListener('click', fillNextCustomerCode);
  document.getElementById('addCancelBtn').addEventListener('click', () => {
    document.getElementById('addCustomerForm').reset();
    switchView('list');
  });
  document.getElementById('addCustomerForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    clearFormErrors('addCustomerForm');
    const fd = new FormData(e.target);
    const body = Object.fromEntries(fd.entries());
    try {
      const res = await apiFetch('/api/customers', { method: 'POST', body: JSON.stringify(body) });
      showToast(res.message);
      e.target.reset();
      switchView('list');
    } catch (err) {
      if (err.payload?.errors) showFormErrors('addCustomerForm', err.payload.errors);
      showToast(err.message, 'error');
    }
  });

  // Edit Customer form
  document.getElementById('editSelector').addEventListener('change', (e) => {
    clearFormErrors('editCustomerForm');
    fillEditForm(e.target.value);
  });
  document.getElementById('editCustomerForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    clearFormErrors('editCustomerForm');
    const maKh = document.getElementById('editMaKh').value;
    if (!maKh) return;
    const fd = new FormData(e.target);
    const body = Object.fromEntries(fd.entries());
    try {
      const res = await apiFetch(`/api/customers/${encodeURIComponent(maKh)}`, {
        method: 'PUT',
        body: JSON.stringify(body),
      });
      showToast(res.message);
      switchView('list');
    } catch (err) {
      if (err.payload?.errors) showFormErrors('editCustomerForm', err.payload.errors);
      showToast(err.message, 'error');
    }
  });

  // Delete view actions
  document.getElementById('deleteSearchInput').addEventListener('input', renderDeleteList);
  document.getElementById('deleteCancelBtn').addEventListener('click', () => switchView('list'));
  document.getElementById('confirmDeleteBtn').addEventListener('click', async () => {
    if (!state.selectedDeleteMaKh) return;
    try {
      const res = await apiFetch(`/api/customers/${encodeURIComponent(state.selectedDeleteMaKh)}`, {
        method: 'DELETE',
      });
      showToast(res.message);
      state.selectedDeleteMaKh = null;
      await prepareDeleteView();
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  // Management sub-tabs
  document.querySelectorAll('#mgmtTabs .mgmt-tab').forEach((btn) => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#mgmtTabs .mgmt-tab').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      state.mgmtTab = btn.dataset.tab;
      renderManagement();
    });
  });

  document.getElementById('openNewBookingBtn').addEventListener('click', () => {
    const khSel = document.getElementById('bookingKhSelect');
    khSel.innerHTML = state.customers.map(
      (c) => `<option value="${esc(c.ma_kh)}">${esc(c.ma_kh)} – ${esc(c.ho_ten)}</option>`
    ).join('');
    openModal('bookingModal');
  });

  document.getElementById('newBookingForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.target).entries());
    try {
      const res = await apiFetch('/api/bookings', { method: 'POST', body: JSON.stringify(body) });
      showToast(res.message);
      closeModal('bookingModal');
      loadManagement();
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  document.getElementById('updatePaymentForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('payBookingId').value;
    const da_thanh_toan = document.getElementById('payAmountInput').value;
    const trang_thai_tour = document.getElementById('payStatusSelect').value;
    try {
      const res = await apiFetch(`/api/bookings/${id}`, {
        method: 'PATCH',
        body: JSON.stringify({ da_thanh_toan, trang_thai_tour }),
      });
      showToast(res.message);
      closeModal('paymentModal');
      loadManagement();
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  document.getElementById('addNotifForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const input = document.getElementById('newNotifInput');
    if (!input.value.trim()) return;
    try {
      const res = await apiFetch('/api/notifications', {
        method: 'POST',
        body: JSON.stringify({ tieu_de: input.value.trim(), loai: 'tour' }),
      });
      input.value = '';
      showToast(res.message);
      loadManagement();
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  // Settings forms
  document.getElementById('addTourForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.target).entries());
    try {
      const res = await apiFetch('/api/tours', { method: 'POST', body: JSON.stringify(body) });
      showToast(res.message);
      e.target.reset();
      loadSettings();
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  document.getElementById('changePasswordForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.target).entries());
    try {
      const res = await apiFetch('/api/settings/password', { method: 'POST', body: JSON.stringify(body) });
      showToast(res.message);
      e.target.reset();
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  // Initial load
  loadOverview();
});
