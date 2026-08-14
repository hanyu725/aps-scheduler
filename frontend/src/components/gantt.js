const GanttChart = {
  template: `
  <div>
    <el-card shadow="hover">
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
          <span>排产甘特图</span>
          <div style="display:flex;align-items:center;gap:12px;font-size:13px">
            <el-select v-model="viewMode" placeholder="视图" size="small" style="width:130px" @change="onViewChange">
              <el-option label="整体视图" value="all"/>
              <el-option label="按产品" value="product"/>
              <el-option label="按设备类别" value="equipment_type"/>
            </el-select>
            <el-select v-if="viewMode==='product'" v-model="selectedProduct" placeholder="选择产品" clearable size="small" style="width:160px" @change="onFilterChange">
              <el-option v-for="p in productList" :key="p" :label="p" :value="p"/>
            </el-select>
            <el-select v-if="viewMode==='equipment_type'" v-model="selectedEquipType" placeholder="选择设备类别" clearable size="small" style="width:160px" @change="onFilterChange">
              <el-option v-for="t in equipTypeList" :key="t" :label="t" :value="t"/>
            </el-select>
            <el-button size="small" icon="Refresh" @click="fetchAndRender">刷新</el-button>
            <span><span style="display:inline-block;width:14px;height:14px;background:#67C23A;border-radius:2px;vertical-align:middle;margin-right:4px"></span>已排产</span>
            <span><span style="display:inline-block;width:14px;height:14px;background:#303133;border-radius:2px;vertical-align:middle;margin-right:4px"></span>已锁定</span>
            <span style="color:#909399">设备 {{ equipmentCount }} / 任务 {{ taskCount }}</span>
          </div>
        </div>
      </template>
      <div v-show="hasData" id="ganttChart" style="width:100%;height:500px"></div>
      <el-empty v-if="!hasData && !loading" description="暂无排产数据，请先执行排产"/>
      <div v-if="loading" style="text-align:center;padding:60px"><el-icon class="is-loading" :size="32"><i class="el-icon-loading"></i></el-icon></div>
    </el-card>

    <el-dialog v-model="detailDialog.visible" title="任务详情" width="420px">
      <el-descriptions :column="1" border>
        <el-descriptions-item label="调度ID">{{ detailDialog.task.scheduleId }}</el-descriptions-item>
        <el-descriptions-item label="订单号">{{ detailDialog.task.orderNo }}</el-descriptions-item>
        <el-descriptions-item label="工序">{{ detailDialog.task.processName }}</el-descriptions-item>
        <el-descriptions-item label="设备">{{ detailDialog.task.equipment }}</el-descriptions-item>
        <el-descriptions-item label="开始时间">{{ detailDialog.task.startStr }}</el-descriptions-item>
        <el-descriptions-item label="结束时间">{{ detailDialog.task.endStr }}</el-descriptions-item>
        <el-descriptions-item label="锁定状态">
          <span v-if="detailDialog.task.isLocked" style="color:#F56C6C;font-weight:bold">&#128274; 已锁定</span>
          <span v-else style="color:#909399">未锁定</span>
        </el-descriptions-item>
      </el-descriptions>
      <template #footer>
        <el-button @click="detailDialog.visible=false">关闭</el-button>
        <el-button v-if="!detailDialog.task.isLocked" type="warning" @click="lockFromDetail">锁定</el-button>
        <el-button v-else type="info" @click="askUnlockFromDetail">解锁</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="unlockConfirm.visible" title="确认解锁" width="400px">
      <p>解锁将释放设备资源，订单恢复已排产状态，确认解锁？</p>
      <template #footer>
        <el-button @click="unlockConfirm.visible=false">取消</el-button>
        <el-button type="danger" @click="doUnlockFromDetail">确认解锁</el-button>
      </template>
    </el-dialog>
  </div>`,
  setup() {
    const hasData = Vue.ref(false);
    const loading = Vue.ref(false);
    const equipmentCount = Vue.ref(0);
    const taskCount = Vue.ref(0);
    const viewMode = Vue.ref('all');
    const selectedProduct = Vue.ref('');
    const selectedEquipType = Vue.ref('');
    const productList = Vue.ref([]);
    const equipTypeList = Vue.ref([]);

    const detailDialog = Vue.reactive({ visible: false, task: { scheduleId:'', orderNo:'', processName:'', equipment:'', startStr:'', endStr:'', isLocked:false } });
    const unlockConfirm = Vue.reactive({ visible: false, scheduleId: null });

    let chartInstance = null;
    let rawGanttData = [];     // 原始 API 数据
    let ganttMeta = [];        // 当前渲染的元数据

    // 根据设备名提取类别关键词
    function getEquipType(name) {
      if (!name) return '其他';
      var n = name.toLowerCase();
      if (n.indexOf('橡胶') >= 0 || n.indexOf('rubber') >= 0) return '橡胶类';
      if (n.indexOf('冲压') >= 0 || n.indexOf('冲床') >= 0) return '冲压类';
      if (n.indexOf('注塑') >= 0) return '注塑类';
      if (n.indexOf('cnc') >= 0 || n.indexOf('加工中心') >= 0 || n.indexOf('数控') >= 0) return '数控类';
      if (n.indexOf('组装') >= 0 || n.indexOf('装配') >= 0) return '组装类';
      if (n.indexOf('检测') >= 0 || n.indexOf('质检') >= 0) return '检测类';
      if (n.indexOf('包装') >= 0) return '包装类';
      return '其他';
    }

    // 根据当前筛选条件过滤数据
    function getFilteredData() {
      if (!rawGanttData || !rawGanttData.length) return [];
      if (viewMode.value === 'all') return rawGanttData;

      if (viewMode.value === 'product' && selectedProduct.value) {
        // 按产品过滤：只保留包含该产品任务的设备
        return rawGanttData.map(function(eq) {
          var filteredTasks = (eq.tasks || []).filter(function(t) {
            return t.order_no === selectedProduct.value;
          });
          if (!filteredTasks.length) return null;
          return { equipment_name: eq.equipment_name, tasks: filteredTasks };
        }).filter(Boolean);
      }

      if (viewMode.value === 'equipment_type' && selectedEquipType.value) {
        // 按设备类别过滤
        return rawGanttData.filter(function(eq) {
          return getEquipType(eq.equipment_name) === selectedEquipType.value;
        });
      }

      return rawGanttData;
    }

    // 提取产品列表
    function extractProducts(data) {
      var set = {};
      (data || []).forEach(function(eq) {
        (eq.tasks || []).forEach(function(t) {
          if (t.order_no) set[t.order_no] = true;
        });
      });
      return Object.keys(set).sort();
    }

    // 提取设备类别列表
    function extractEquipTypes(data) {
      var set = {};
      (data || []).forEach(function(eq) {
        var t = getEquipType(eq.equipment_name);
        set[t] = true;
      });
      return Object.keys(set).sort();
    }

    const fetchAndRender = async () => {
      loading.value = true;
      try {
        var res = await api.get('/schedule/gantt');
        rawGanttData = res.data || [];
        productList.value = extractProducts(rawGanttData);
        equipTypeList.value = extractEquipTypes(rawGanttData);
        // 如果当前筛选条件下无数据，重置视图
        if (!rawGanttData.length) { hasData.value = false; return; }
        renderWithFilter();
      } catch(e) {
        hasData.value = false;
        ElementPlus.ElMessage.error('加载甘特图失败');
      } finally {
        loading.value = false;
      }
    };

    const onViewChange = function() {
      selectedProduct.value = '';
      selectedEquipType.value = '';
      if (rawGanttData.length) renderWithFilter();
    };

    const onFilterChange = function() {
      if (rawGanttData.length) renderWithFilter();
    };

    function renderWithFilter() {
      var filtered = getFilteredData();
      if (!filtered || !filtered.length) { hasData.value = false; return; }
      hasData.value = true;
      // 使用 Vue.nextTick 确保 DOM 更新后再渲染图表
      Vue.nextTick(function() {
        // 再等一个微任务确保浏览器布局完成
        setTimeout(function() { renderGantt(filtered); }, 0);
      });
    }

    function renderGantt(ganttData) {
      var el = document.getElementById('ganttChart');
      if (!el) { console.warn('[Gantt] element not found'); return; }
      if (typeof echarts === 'undefined') { console.warn('[Gantt] echarts not loaded'); return; }

      // 确保 echarts.init 能获取容器尺寸
      if (el.clientWidth === 0 || el.clientHeight === 0) {
        // 容器无尺寸，延迟重试
        setTimeout(function() { renderGantt(ganttData); }, 200);
        return;
      }

      var equipmentNames = [];
      var chartData = [];   // [{value: [equipName, start, end]}, ...]
      var meta = [];        // full metadata for tooltip/click

      ganttData.forEach(function(eq, eqIdx) {
        var eqName = eq.equipment_name || ('设备' + (eqIdx + 1));
        equipmentNames.push(eqName);
        (eq.tasks || []).forEach(function(t) {
          var st = t.start_time ? new Date(t.start_time).getTime() : null;
          var et = t.end_time ? new Date(t.end_time).getTime() : null;
          if (st === null || et === null || isNaN(st) || isNaN(et)) return;
          chartData.push({ value: [eqName, st, et] });
          meta.push({
            scheduleId: t.schedule_id,
            equipmentName: eq.equipment_name,
            orderNo: t.order_no || '',
            processName: t.process_name || '',
            isLocked: t.is_locked,
            start: st,
            end: et
          });
        });
      });
      ganttMeta = meta;
      equipmentCount.value = equipmentNames.length;
      taskCount.value = meta.length;

      if (!chartData.length) { hasData.value = false; return; }

      // 销毁旧实例
      if (chartInstance) {
        try { chartInstance.dispose(); } catch(e) {}
        chartInstance = null;
      }

      chartInstance = echarts.init(el);

      chartInstance.on('click', function(params) {
        if (params.componentType === 'series' && params.dataIndex !== undefined) {
          var m = meta[params.dataIndex];
          if (m) {
            detailDialog.task = {
              scheduleId: m.scheduleId, orderNo: m.orderNo,
              processName: m.processName, equipment: m.equipmentName,
              startStr: new Date(m.start).toLocaleString('zh-CN'),
              endStr: new Date(m.end).toLocaleString('zh-CN'),
              isLocked: m.isLocked
            };
            detailDialog.visible = true;
          }
        }
      });

      var allTimes = [];
      meta.forEach(function(m) { allTimes.push(m.start, m.end); });
      var minTime = allTimes.length ? Math.min.apply(null, allTimes) : Date.now();
      var maxTime = allTimes.length ? Math.max.apply(null, allTimes) : Date.now();

      chartInstance.setOption({
        tooltip: {
          formatter: function(p) {
            var m = meta[p.dataIndex];
            if (!m) return '';
            return m.orderNo + ' - ' + m.processName + '<br/>' +
              new Date(m.start).toLocaleString('zh-CN') + ' ~ ' +
              new Date(m.end).toLocaleString('zh-CN') + '<br/>' +
              (m.isLocked ? '\uD83D\uDD12 已锁定' : '未锁定');
          }
        },
        grid: { left: 150, right: 30, top: 40, bottom: 30 },
        xAxis: {
          type: 'time',
          min: minTime - 3600000,
          max: maxTime + 3600000,
          axisLabel: { formatter: '{MM}-{dd} {HH}:{mm}' }
        },
        yAxis: {
          type: 'category',
          data: equipmentNames,
          axisLabel: { width: 130, overflow: 'truncate' }
        },
        series: [{
          type: 'custom',
          renderItem: function(params, api) {
            var catName = api.value(0);
            var startVal = api.value(1);
            var endVal = api.value(2);
            if (catName == null || startVal == null || endVal == null) return null;
            var startPt = api.coord([startVal, catName]);
            var endPt = api.coord([endVal, catName]);
            if (!startPt || !endPt) return null;
            var h = api.size([0, 1])[1] * 0.6;
            var m = meta[api.dataIndex];
            var fill = (m && m.isLocked) ? '#303133' : '#67C23A';
            return {
              type: 'rect',
              shape: { x: startPt[0], y: startPt[1] - h / 2, width: Math.max(endPt[0] - startPt[0], 2), height: h },
              style: api.style({ fill: fill })
            };
          },
          encode: { x: [1, 2], y: 0 },
          data: chartData
        }]
      });

      // resize 监听
      var onResize = function() { chartInstance && chartInstance.resize(); };
      window.removeEventListener('resize', onResize);
      window.addEventListener('resize', onResize);
    }

    Vue.onMounted(fetchAndRender);

    const lockFromDetail = async () => {
      try {
        await api.post('/schedule/lock', { ids: [detailDialog.task.scheduleId] });
        ElementPlus.ElMessage.success('已锁定');
        detailDialog.visible = false;
        fetchAndRender();
      } catch(e) { ElementPlus.ElMessage.error('锁定失败'); }
    };

    const askUnlockFromDetail = () => {
      unlockConfirm.scheduleId = detailDialog.task.scheduleId;
      unlockConfirm.visible = true;
    };

    const doUnlockFromDetail = async () => {
      try {
        await api.post('/schedule/unlock', { ids: [unlockConfirm.scheduleId], confirm: true });
        ElementPlus.ElMessage.success('已解锁');
        unlockConfirm.visible = false;
        detailDialog.visible = false;
        fetchAndRender();
      } catch(e) { ElementPlus.ElMessage.error(e.response?.data?.detail || '解锁失败'); }
    };

    const confirmUnlockAll = async () => {
      try {
        var lockedIds = ganttMeta.filter(function(t) { return t.isLocked; }).map(function(t) { return t.scheduleId; });
        if (!lockedIds.length) { ElementPlus.ElMessage.info('没有锁定的任务'); return; }
        await ElementPlus.ElMessageBox.confirm(
          '确认解锁全部 ' + lockedIds.length + ' 个任务？', '全部解锁',
          { type: 'warning', confirmButtonText: '确认解锁', cancelButtonText: '取消' }
        );
        await api.post('/schedule/unlock', { ids: lockedIds, confirm: true });
        ElementPlus.ElMessage.success('已全部解锁');
        fetchAndRender();
      } catch(e) { if (e !== 'cancel') ElementPlus.ElMessage.error(e.response?.data?.detail || '解锁失败'); }
    };

    return {
      hasData, loading, equipmentCount, taskCount,
      viewMode, selectedProduct, selectedEquipType,
      productList, equipTypeList,
      detailDialog, unlockConfirm,
      fetchAndRender, onViewChange, onFilterChange,
      confirmUnlockAll, lockFromDetail, askUnlockFromDetail, doUnlockFromDetail
    };
  }
};
