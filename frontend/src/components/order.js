const OrderManagement = {
  template: `
  <div>
    <el-row style="margin-bottom:15px">
      <el-col :span="12">
        <el-button type="primary" @click="openDialog()">新增订单</el-button>
        <el-button type="success" icon="Download" @click="exportCSV">导出CSV</el-button>
        <el-button type="warning" icon="Upload" @click="triggerImport">导入CSV</el-button>
        <input type="file" accept=".csv" ref="fileInput" style="display:none" @change="importCSV"/>
        <el-select v-model="statusFilter" placeholder="状态筛选" clearable style="margin-left:10px;width:140px" @change="onFilterChange">
          <el-option v-for="s in ['待排产','已排产','生产中','已完成']" :key="s" :label="s" :value="s"/>
        </el-select>
      </el-col>
      <el-col :span="12" style="text-align:right">
        <el-button type="success" @click="runSchedule" :loading="scheduling">提交排产</el-button>
      </el-col>
    </el-row>
    <el-table :data="list" border stripe>
      <el-table-column prop="order_no" label="订单号" width="140"/>
      <el-table-column prop="product_name" label="产品名称" width="140"/>
      <el-table-column prop="quantity" label="数量" width="80"/>
      <el-table-column prop="delivery_date" label="交期" width="120"/>
      <el-table-column prop="priority" label="优先级" width="80"/>
      <el-table-column prop="customer_level" label="客户等级" width="90"/>
      <el-table-column label="状态" width="90">
        <template #default="{row}"><el-tag :type="row.status==='已排产'?'success':row.status==='生产中'?'warning':'info'" size="small">{{ row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="140">
        <template #default="{row}">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-popconfirm title="确定删除？" @confirm="del(row.id)"><template #reference><el-button size="small" type="danger">删除</el-button></template></el-popconfirm>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" :page-sizes="[10,20,50,100,200]" layout="total,sizes,prev,pager,next,jumper" @size-change="fetch" @current-change="fetch" style="margin-top:16px"/>
    <el-dialog :title="form.id?'编辑订单':'新增订单'" v-model="visible" width="500px">
      <el-form :model="form" label-width="80px">
        <el-form-item label="订单号"><el-input v-model="form.order_no"/></el-form-item>
        <el-form-item label="产品名称"><el-input v-model="form.product_name"/></el-form-item>
        <el-form-item label="数量"><el-input-number v-model="form.quantity" :min="1"/></el-form-item>
        <el-form-item label="交期"><el-date-picker v-model="form.delivery_date" type="date" value-format="YYYY-MM-DD"/></el-form-item>
        <el-form-item label="优先级"><el-slider v-model="form.priority" :min="1" :max="10" show-input/></el-form-item>
        <el-form-item label="客户等级"><el-select v-model="form.customer_level"><el-option label="VIP" value="VIP"/><el-option label="普通" value="普通"/></el-select></el-form-item>
      </el-form>
      <template #footer><el-button @click="visible=false">取消</el-button><el-button type="primary" @click="save">保存</el-button></template>
    </el-dialog>
  </div>`,
  setup() {
    const list = Vue.ref([]);
    const visible = Vue.ref(false);
    const scheduling = Vue.ref(false);
    const statusFilter = Vue.ref('');
    const form = Vue.reactive({ id: null, order_no: '', product_name: '', quantity: 1, delivery_date: '', priority: 5, customer_level: '普通' });
    const page = Vue.ref(1);
    const pageSize = Vue.ref(20);
    const total = Vue.ref(0);
    const onFilterChange = () => { page.value = 1; fetch(); };
    const fetch = async () => { try { var params = {page:page.value, page_size:pageSize.value}; if(statusFilter.value) params.status = statusFilter.value; var r = await api.get('/orders', {params:params}); list.value = r.data.items; total.value = r.data.total; } catch(e) { ElementPlus.ElMessage.error('加载失败'); } };
    Vue.onMounted(fetch);
    const openDialog = (row) => { Object.assign(form, row || { id:null, order_no:'', product_name:'', quantity:1, delivery_date:'', priority:5, customer_level:'普通' }); visible.value = true; };
    const save = async () => {
      try {
        if (form.id) await api.put('/orders/' + form.id, form);
        else await api.post('/orders', form);
        ElementPlus.ElMessage.success('保存成功'); visible.value = false; fetch();
      } catch(e) { ElementPlus.ElMessage.error('保存失败'); }
    };
    const del = async (id) => { try { await api.delete('/orders/'+id); ElementPlus.ElMessage.success('已删除'); fetch(); } catch(e) { ElementPlus.ElMessage.error('删除失败'); } };
    const fileInput = Vue.ref(null);
    const exportCSV = () => { window.open('/api/orders/export', '_blank'); };
    const triggerImport = () => { fileInput.value.click(); };
    const importCSV = async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const fd = new FormData();
      fd.append('file', file);
      try {
        const res = await fetch('/api/orders/import', { method: 'POST', body: fd });
        const data = await res.json();
        if (data.success) {
          let msg = '导入成功，共新增' + data.created + '条，更新' + data.updated + '条';
          if (data.errors && data.errors.length > 0) {
            msg += '，但有' + data.errors.length + '条错误';
            data.errors.forEach(function(err) { ElementPlus.ElMessage.warning(err); });
          }
          ElementPlus.ElMessage.success(msg);
        } else {
          if (data.errors && data.errors.length > 0) {
            data.errors.forEach(function(err) { ElementPlus.ElMessage.error(err); });
          } else {
            ElementPlus.ElMessage.error(data.error || '导入失败');
          }
        }
        fetch();
      } catch(e) { ElementPlus.ElMessage.error('导入失败: ' + (e.message || e)); }
      e.target.value = '';
    };
    const runSchedule = async () => { scheduling.value = true; try { const res = await api.post('/schedule/run'); ElementPlus.ElMessage.success(res.data.message || '排产完成'); fetch(); } catch(e) { ElementPlus.ElMessage.error('排产失败'); } finally { scheduling.value = false; } };
    return { list, visible, scheduling, statusFilter, form, page, pageSize, total, onFilterChange, openDialog, save, del, fileInput, exportCSV, triggerImport, importCSV, runSchedule, fetch };
  }
};
