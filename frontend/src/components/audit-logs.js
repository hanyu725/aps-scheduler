const AuditLogs = {
  template: `
  <div>
    <div style="margin-bottom:15px">
      <el-radio-group v-model="actionFilter" size="small" @change="fetch">
        <el-radio-button label="">全部</el-radio-button>
        <el-radio-button label="CREATE">创建</el-radio-button>
        <el-radio-button label="UPDATE">更新</el-radio-button>
        <el-radio-button label="DELETE">删除</el-radio-button>
        <el-radio-button label="IMPORT">导入</el-radio-button>
      </el-radio-group>
    </div>
    <el-table :data="list" border stripe max-height="calc(100vh - 250px)" style="width:100%">
      <el-table-column prop="id" label="ID" width="60"/>
      <el-table-column prop="user_name" label="用户" width="90"/>
      <el-table-column prop="action" label="操作" width="80">
        <template #default="{row}">
          <el-tag size="small" :type="actionType(row.action)">{{ row.action }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="target_type" label="目标类型" width="100"/>
      <el-table-column prop="target_id" label="目标ID" width="80"/>
      <el-table-column prop="old_value" label="旧值" min-width="150">
        <template #default="{row}"><pre style="margin:0;font-size:12px;max-height:80px;overflow:auto">{{ formatValue(row.old_value) }}</pre></template>
      </el-table-column>
      <el-table-column prop="new_value" label="新值" min-width="150">
        <template #default="{row}"><pre style="margin:0;font-size:12px;max-height:80px;overflow:auto">{{ formatValue(row.new_value) }}</pre></template>
      </el-table-column>
      <el-table-column prop="ip_address" label="IP地址" width="130"/>
      <el-table-column prop="created_at" label="时间" width="170">
        <template #default="{row}">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
    </el-table>
    <el-pagination
      v-model:current-page="page"
      :page-size="pageSize"
      :total="total"
      :page-sizes="[10,20,50,100,200]"
      layout="total,sizes,prev,pager,next,jumper"
      @size-change="fetch"
      @current-change="fetch"
      style="margin-top:16px"/>
  </div>`,
  setup() {
    const list = Vue.ref([]);
    const actionFilter = Vue.ref('');
    const page = Vue.ref(1);
    const pageSize = Vue.ref(20);
    const total = Vue.ref(0);

    const formatTime = function(val) {
      if (!val) return '-';
      try { return new Date(val).toLocaleString('zh-CN'); } catch(e) { return val; }
    };

    const formatValue = function(val) {
      if (!val) return '-';
      try {
        var obj = typeof val === 'string' ? JSON.parse(val) : val;
        if (typeof obj === 'object') return JSON.stringify(obj, null, 2);
        return String(val);
      } catch(e) {
        return String(val);
      }
    };

    const actionType = function(action) {
      switch(action) {
        case 'CREATE': return 'success';
        case 'UPDATE': return 'warning';
        case 'DELETE': return 'danger';
        case 'IMPORT': return 'info';
        default: return '';
      }
    };

    const fetch = async function() {
      try {
        var params = { page: page.value, page_size: pageSize.value };
        if (actionFilter.value) params.action = actionFilter.value;
        var res = await api.get('/audit-logs', { params: params });
        list.value = res.data.items || [];
        total.value = res.data.total || 0;
      } catch(e) {
        ElementPlus.ElMessage.error('加载审计日志失败: ' + (e.message || e));
      }
    };

    Vue.onMounted(fetch);

    return { list, actionFilter, page, pageSize, total, fetch, formatTime, formatValue, actionType };
  }
};
