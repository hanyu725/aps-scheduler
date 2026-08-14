const ErrorLogs = {
  template: `
  <div>
    <div style="margin-bottom:15px;display:flex;gap:15px;align-items:center">
      <span style="font-size:14px;color:#606266">来源：</span>
      <el-radio-group v-model="sourceFilter" size="small" @change="fetch">
        <el-radio-button label="">全部</el-radio-button>
        <el-radio-button label="frontend">前端</el-radio-button>
        <el-radio-button label="backend">后端</el-radio-button>
      </el-radio-group>
      <span style="font-size:14px;color:#606266;margin-left:10px">状态：</span>
      <el-radio-group v-model="resolvedFilter" size="small" @change="fetch">
        <el-radio-button label="">全部</el-radio-button>
        <el-radio-button label="true">已解决</el-radio-button>
        <el-radio-button label="false">未解决</el-radio-button>
      </el-radio-group>
    </div>
    <el-table :data="list" border stripe max-height="calc(100vh - 250px)" style="width:100%" @row-click="toggleExpand">
      <el-table-column prop="id" label="ID" width="60"/>
      <el-table-column prop="timestamp" label="时间" width="170">
        <template #default="{row}">{{ formatTime(row.timestamp) }}</template>
      </el-table-column>
      <el-table-column prop="source" label="来源" width="80">
        <template #default="{row}">
          <el-tag size="small" :type="row.source === 'frontend' ? 'primary' : 'warning'">{{ row.source }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="module" label="模块" width="100"/>
      <el-table-column prop="error_type" label="错误类型" width="120"/>
      <el-table-column prop="error_message" label="错误信息" min-width="200" show-overflow-tooltip/>
      <el-table-column prop="resolved" label="状态" width="90">
        <template #default="{row}">
          <el-tag size="small" :type="row.resolved ? 'success' : 'danger'">{{ row.resolved ? '已解决' : '未解决' }}</el-tag>
        </template>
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
    <el-dialog title="错误详情" v-model="detailVisible" width="700px">
      <el-descriptions :column="2" border>
        <el-descriptions-item label="ID">{{ detail.id }}</el-descriptions-item>
        <el-descriptions-item label="时间">{{ formatTime(detail.timestamp) }}</el-descriptions-item>
        <el-descriptions-item label="来源">{{ detail.source }}</el-descriptions-item>
        <el-descriptions-item label="模块">{{ detail.module }}</el-descriptions-item>
        <el-descriptions-item label="错误类型">{{ detail.error_type }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag size="small" :type="detail.resolved ? 'success' : 'danger'">{{ detail.resolved ? '已解决' : '未解决' }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="错误信息" :span="2">{{ detail.error_message }}</el-descriptions-item>
        <el-descriptions-item label="堆栈跟踪" :span="2">
          <pre style="max-height:300px;overflow:auto;font-size:12px;background:#f5f7fa;padding:10px;border-radius:4px">{{ detail.stack_trace || '无' }}</pre>
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>`,
  setup() {
    const list = Vue.ref([]);
    const sourceFilter = Vue.ref('');
    const resolvedFilter = Vue.ref('');
    const page = Vue.ref(1);
    const pageSize = Vue.ref(20);
    const total = Vue.ref(0);
    const detailVisible = Vue.ref(false);
    const detail = Vue.reactive({});

    const formatTime = function(val) {
      if (!val) return '-';
      try { return new Date(val).toLocaleString('zh-CN'); } catch(e) { return val; }
    };

    const toggleExpand = function(row) {
      Object.assign(detail, row);
      detailVisible.value = true;
    };

    const fetch = async function() {
      try {
        var params = { page: page.value, page_size: pageSize.value };
        if (sourceFilter.value) params.source = sourceFilter.value;
        if (resolvedFilter.value) params.resolved = resolvedFilter.value;
        var res = await api.get('/error-logs', { params: params });
        list.value = res.data.items || [];
        total.value = res.data.total || 0;
      } catch(e) {
        ElementPlus.ElMessage.error('加载错误日志失败: ' + (e.message || e));
      }
    };

    Vue.onMounted(fetch);

    return { list, sourceFilter, resolvedFilter, page, pageSize, total, detailVisible, detail, formatTime, toggleExpand, fetch };
  }
};
