const Process = {
  template: `
  <div>
    <el-button type="primary" @click="openDialog()" style="margin-bottom:15px">新增工序</el-button>
    <el-button type="success" icon="Download" @click="exportCSV" style="margin-bottom:15px">导出CSV</el-button>
    <el-button type="warning" icon="Upload" @click="triggerImport" style="margin-bottom:15px">导入CSV</el-button>
    <input type="file" accept=".csv" ref="fileInput" style="display:none" @change="importCSV"/>
    <el-table :data="list" border stripe>
      <el-table-column prop="code" label="编号" width="100"/>
      <el-table-column prop="name" label="名称" width="120"/>
      <el-table-column prop="sequence" label="顺序号" width="80"/>
      <el-table-column prop="required_equipment_type" label="所需设备" width="120"/>
      <el-table-column prop="prep_time" label="准备时间(h)" width="100"/>
      <el-table-column prop="process_time" label="加工时间(h)" width="100"/>
      <el-table-column label="并行" width="70">
        <template #default="{row}"><el-tag :type="row.is_parallel?'success':'info'" size="small">{{ row.is_parallel?'是':'否' }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="140">
        <template #default="{row}">
          <el-button size="small" @click="openDialog(row)">编辑</el-button>
          <el-popconfirm title="确定删除？" @confirm="del(row.id)"><template #reference><el-button size="small" type="danger">删除</el-button></template></el-popconfirm>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination v-model:current-page="page" :page-size="pageSize" :total="total" :page-sizes="[10,20,50,100,200]" layout="total,sizes,prev,pager,next,jumper" @size-change="fetch" @current-change="fetch" style="margin-top:16px"/>
    <el-dialog :title="form.id?'编辑工序':'新增工序'" v-model="visible" width="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="编号"><el-input v-model="form.code"/></el-form-item>
        <el-form-item label="名称"><el-input v-model="form.name"/></el-form-item>
        <el-form-item label="顺序号"><el-input-number v-model="form.sequence" :min="1"/></el-form-item>
        <el-form-item label="所需设备"><el-input v-model="form.required_equipment_type"/></el-form-item>
        <el-form-item label="准备时间(h)"><el-input-number v-model="form.prep_time" :min="0" :precision="1"/></el-form-item>
        <el-form-item label="加工时间(h)"><el-input-number v-model="form.process_time" :min="0" :precision="1"/></el-form-item>
        <el-form-item label="是否并行"><el-switch v-model="form.is_parallel"/></el-form-item>
      </el-form>
      <template #footer><el-button @click="visible=false">取消</el-button><el-button type="primary" @click="save">保存</el-button></template>
    </el-dialog>
  </div>`,
  setup() {
    const list = Vue.ref([]);
    const visible = Vue.ref(false);
    const form = Vue.reactive({ id: null, code: '', name: '', sequence: 1, required_equipment_type: '', prep_time: 0, process_time: 0, is_parallel: false });
    const page = Vue.ref(1);
    const pageSize = Vue.ref(20);
    const total = Vue.ref(0);
    const fetch = async () => { try { var r = await api.get('/processes', {params:{page:page.value, page_size:pageSize.value}}); list.value = r.data.items; total.value = r.data.total; } catch(e) { ElementPlus.ElMessage.error('加载失败'); } };
    Vue.onMounted(fetch);
    const openDialog = (row) => { Object.assign(form, row || { id:null, code:'', name:'', sequence:1, required_equipment_type:'', prep_time:0, process_time:0, is_parallel:false }); visible.value = true; };
    const save = async () => {
      try {
        if (form.id) await api.put('/processes/' + form.id, form);
        else await api.post('/processes', form);
        ElementPlus.ElMessage.success('保存成功'); visible.value = false; fetch();
      } catch(e) { ElementPlus.ElMessage.error('保存失败'); }
    };
    const del = async (id) => { try { await api.delete('/processes/'+id); ElementPlus.ElMessage.success('已删除'); fetch(); } catch(e) { ElementPlus.ElMessage.error('删除失败'); } };
    const fileInput = Vue.ref(null);
    const exportCSV = () => { window.open('/api/processes/export', '_blank'); };
    const triggerImport = () => { fileInput.value.click(); };
    const importCSV = async (e) => {
      const file = e.target.files[0];
      if (!file) return;
      const fd = new FormData();
      fd.append('file', file);
      try {
        const res = await fetch('/api/processes/import', { method: 'POST', body: fd });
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
