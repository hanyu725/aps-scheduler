const Equipment = {
  template: `
  <div>
    <el-button type="primary" @click="openDialog()" style="margin-bottom:15px">新增设备</el-button>
    <el-button type="success" icon="Download" @click="exportCSV" style="margin-bottom:15px">导出CSV</el-button>
    <el-button type="warning" icon="Upload" @click="triggerImport" style="margin-bottom:15px">导入CSV</el-button>
    <input type="file" accept=".csv" ref="fileInput" style="display:none" @change="importCSV"/>
    <el-table :data="list" border stripe>
      <el-table-column prop="code" label="编号" width="100"/>
      <el-table-column prop="name" label="名称" width="140"/>
      <el-table-column prop="type" label="类型" width="100"/>
      <el-table-column prop="status" label="状态" width="90">
        <template #default="{row}"><el-tag :type="row.status==='运行'?'success':row.status==='待机'?'info':'danger'" size="small">{{ row.status }}</el-tag></template>
      </el-table-column>
      <el-table-column prop="capacity" label="产能" width="90"/>
      <el-table-column prop="workshop" label="车间" width="100"/>
      <el-table-column label="操作" width="140">
        <template #default="{row}">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-popconfirm title="确定删除？" @confirm="del(row.id)"><template #reference><el-button size="small" type="danger">删除</el-button></template></el-popconfirm>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" :page-sizes="[10,20,50,100,200]" layout="total,sizes,prev,pager,next,jumper" @size-change="fetch" @current-change="fetch" style="margin-top:16px"/>
    <el-dialog :title="form.id?'编辑设备':'新增设备'" v-model="visible" width="500px">
      <el-form :model="form" label-width="90px">
        <el-form-item label="编号"><el-input v-model="form.code"/></el-form-item>
        <el-form-item label="名称"><el-input v-model="form.name"/></el-form-item>
        <el-form-item label="类型"><el-input v-model="form.type"/></el-form-item>
        <el-form-item label="状态"><el-select v-model="form.status"><el-option label="运行" value="运行"/><el-option label="待机" value="待机"/><el-option label="故障" value="故障"/></el-select></el-form-item>
        <el-form-item label="产能"><el-input-number v-model="form.capacity" :min="0" :precision="1"/></el-form-item>
        <el-form-item label="车间"><el-input v-model="form.workshop"/></el-form-item>
      </el-form>
      <template #footer><el-button @click="visible=false">取消</el-button><el-button type="primary" @click="save">保存</el-button></template>
    </el-dialog>
  </div>`,
  setup() {
    const list = Vue.ref([]);
    const visible = Vue.ref(false);
    const form = Vue.reactive({ id: null, code: '', name: '', type: '', status: '运行', capacity: 0, workshop: '' });
    const page = Vue.ref(1);
    const pageSize = Vue.ref(20);
    const total = Vue.ref(0);
    const fetch = async () => { try { var r = await api.get('/equipment', {params:{page:page.value, page_size:pageSize.value}}); list.value = r.data.items; total.value = r.data.total; } catch(e) { ElementPlus.ElMessage.error('加载失败'); } };
    Vue.onMounted(fetch);
    const openDialog = (row) => { Object.assign(form, row || { id:null, code:'', name:'', type:'', status:'运行', capacity:0, workshop:'' }); visible.value = true; };
    const save = async () => {
      try {
        if (form.id) await api.put('/equipment/' + form.id, form);
        else await api.post('/equipment', form);
        ElementPlus.ElMessage.success('保存成功'); visible.value = false; fetch();
      } catch(e) { ElementPlus.ElMessage.error('保存失败'); }
    };
    const del = async (id) => { try { await api.delete('/equipment/'+id); ElementPlus.ElMessage.success('已删除'); fetch(); } catch(e) { ElementPlus.ElMessage.error('删除失败'); } };
    const fileInput = Vue.ref(null);
    const exportCSV = () => { window.open('/api/equipment/export', '_blank'); };
    const triggerImport = () => { fileInput.value.click(); };
    const importCSV = async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const fd = new FormData();
      fd.append('file', file);
      try {
        const res = await fetch('/api/equipment/import', { method: 'POST', body: fd });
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
    return { list, visible, form, page, pageSize, total, openDialog, save, del, fileInput, exportCSV, triggerImport, importCSV, fetch };
  }
};
