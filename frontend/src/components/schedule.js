const SchedulePlan = {
  template: `
  <div>
    <el-row style="margin-bottom:15px;align-items:center;flex-wrap:wrap;gap:8px">
      <el-button type="primary" @click="runSchedule" :loading="scheduling">执行排产</el-button>
      <el-button type="warning" @click="lockSelected" :disabled="selectedIds.length===0">锁定选中</el-button>
      <el-button @click="unlockSelected" :disabled="selectedIds.length===0">解锁选中</el-button>
      <el-button type="success" @click="lockAll">全部锁定</el-button>
      <el-button type="danger" @click="unlockAll">全部解锁</el-button>
      <el-tag type="info" style="margin-left:10px">共 {{ total }} 条，已锁定 {{ lockedCount }} 条</el-tag>
    </el-row>
    <el-row style="margin-bottom:12px;gap:8px;flex-wrap:wrap;display:flex;align-items:center">
      <el-input v-model="filters.product_name" placeholder="产品名称" clearable style="width:150px" @change="onFilterChange"/>
      <el-input v-model="filters.process" placeholder="工序" clearable style="width:120px" @change="onFilterChange"/>
      <el-input v-model="filters.equipment" placeholder="设备" clearable style="width:120px" @change="onFilterChange"/>
      <el-select v-model="filters.status" placeholder="状态" clearable style="width:100px" @change="onFilterChange">
        <el-option label="已排产" value="已排产"/><el-option label="已锁定" value="已锁定"/>
      </el-select>
      <el-select v-model="filters.is_locked" placeholder="锁定状态" clearable style="width:110px" @change="onFilterChange">
        <el-option label="已锁定" :value="true"/><el-option label="未锁定" :value="false"/>
      </el-select>
    </el-row>
    <template v-if="results.length">
    <el-table :data="results" border stripe @selection-change="onSelect" ref="tableRef">
      <el-table-column type="selection" width="50"/>
      <el-table-column prop="order_no" label="订单号" width="140"/>
      <el-table-column prop="product_name" label="产品名称" width="140"/>
      <el-table-column prop="process_name" label="工序" width="120"/>
      <el-table-column prop="equipment_name" label="设备" width="150"/>
      <el-table-column prop="start_time" label="开始时间" width="180"/>
      <el-table-column prop="end_time" label="结束时间" width="180"/>
      <el-table-column label="状态" width="100">
        <template #default="{row}">
          <el-tag :type="row.status==='已排产'?'success':row.status==='已锁定'?'warning':'info'" size="small">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="锁定状态" width="110">
        <template #default="{row}">
          <span v-if="row.is_locked" style="color:#F56C6C;font-weight:bold">&#128274; 已锁定</span>
          <span v-else style="color:#909399">未锁定</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100">
        <template #default="{row}">
          <el-button v-if="!row.is_locked" type="warning" size="small" @click="lockRow(row)">锁定</el-button>
          <el-button v-else type="info" size="small" @click="unlockRow(row)">解锁</el-button>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" :page-sizes="[10,20,50,100,200]" layout="total,sizes,prev,pager,next,jumper" @size-change="fetch" @current-change="fetch" style="margin-top:16px;justify-content:flex-end"/>
    </template>
    <el-empty v-else description="暂无排产结果，请先执行排产"/>

    <el-dialog v-model="unlockDialog.visible" title="确认解锁" width="420px">
      <p>{{ unlockDialog.msg }}</p>
      <template #footer>
        <el-button @click="unlockDialog.visible=false">取消</el-button>
        <el-button type="danger" @click="doUnlock">确认解锁</el-button>
      </template>
    </el-dialog>
  </div>`,
  setup() {
    const results = Vue.ref([]);
    const selectedIds = Vue.ref([]);
    const scheduling = Vue.ref(false);
    const tableRef = Vue.ref(null);
    const page = Vue.ref(1);
    const pageSize = Vue.ref(20);
    const total = Vue.ref(0);
    const filters = Vue.reactive({ product_name: '', process: '', equipment: '', status: '', is_locked: null });
    const unlockDialog = Vue.reactive({ visible: false, ids: [], msg: '' });

    const lockedCount = Vue.computed(() => results.value.filter(r => r.is_locked).length);

    const fetch = async () => {
      try {
        var params = {page: page.value, page_size: pageSize.value};
        if (filters.product_name) params.product_name = filters.product_name;
        if (filters.process) params.process = filters.process;
        if (filters.equipment) params.equipment = filters.equipment;
        if (filters.status) params.status = filters.status;
        if (filters.is_locked !== null) params.is_locked = filters.is_locked;
        var r = await api.get('/schedule/results', {params: params});
        results.value = r.data.items;
        total.value = r.data.total;
      } catch(e) { ElementPlus.ElMessage.error('加载失败'); }
    };
    Vue.onMounted(fetch);

    const onFilterChange = () => { page.value = 1; fetch(); };

    const onSelect = (rows) => { selectedIds.value = rows.map(r => r.id); };

    const runSchedule = async () => {
      scheduling.value = true;
      try { const res = await api.post('/schedule/run'); ElementPlus.ElMessage.success(res.data.message || '排产完成'); fetch(); }
      catch(e) { ElementPlus.ElMessage.error('排产失败'); }
      finally { scheduling.value = false; }
    };

    const lockSelected = async () => {
      if (!selectedIds.value.length) return;
      try { const res = await api.post('/schedule/lock', {ids: selectedIds.value}); ElementPlus.ElMessage.success('已锁定 ' + res.data.locked_count + ' 条'); fetch(); }
      catch(e) { ElementPlus.ElMessage.error('锁定失败'); }
    };

    const unlockSelected = () => {
      if (!selectedIds.value.length) return;
      unlockDialog.visible = true;
      unlockDialog.ids = [...selectedIds.value];
      unlockDialog.msg = '解锁将释放设备资源，订单恢复已排产状态，确认解锁？';
    };

    const lockAll = async () => {
      const ids = results.value.filter(r => !r.is_locked).map(r => r.id);
      if (!ids.length) { ElementPlus.ElMessage.info('没有可锁定的记录'); return; }
      try { const res = await api.post('/schedule/lock', {ids}); ElementPlus.ElMessage.success('已锁定 ' + res.data.locked_count + ' 条'); fetch(); }
      catch(e) { ElementPlus.ElMessage.error('锁定失败'); }
    };

    const unlockAll = () => {
      const ids = results.value.filter(r => r.is_locked).map(r => r.id);
      if (!ids.length) { ElementPlus.ElMessage.info('没有可解锁的记录'); return; }
      unlockDialog.visible = true;
      unlockDialog.ids = ids;
      unlockDialog.msg = '解锁全部 ' + ids.length + ' 条已锁定记录，将释放设备资源，订单恢复已排产状态，确认解锁？';
    };

    const lockRow = async (row) => {
      try { await api.post('/schedule/lock', {ids: [row.id]}); ElementPlus.ElMessage.success('已锁定'); fetch(); }
      catch(e) { ElementPlus.ElMessage.error('锁定失败'); }
    };

    const unlockRow = (row) => {
      unlockDialog.visible = true;
      unlockDialog.ids = [row.id];
      unlockDialog.msg = '解锁将释放设备资源，订单恢复已排产状态，确认解锁？';
    };

    const doUnlock = async () => {
      try {
        const res = await api.post('/schedule/unlock', {ids: unlockDialog.ids, confirm: true});
        ElementPlus.ElMessage.success('已解锁 ' + res.data.unlocked_count + ' 条');
        unlockDialog.visible = false;
        fetch();
      } catch(e) {
        ElementPlus.ElMessage.error(e.response?.data?.detail || '解锁失败');
      }
    };

    return { results, selectedIds, scheduling, tableRef, page, pageSize, total, filters, unlockDialog, lockedCount,
      onFilterChange, onSelect, runSchedule, lockSelected, unlockSelected, lockAll, unlockAll, lockRow, unlockRow, doUnlock, fetch };
  }
};
