const RuleConfig = {
  template: `
  <div>
    <el-button type="primary" @click="saveAll" style="margin-bottom:15px" :loading="saving">保存所有配置</el-button>
    <el-alert title="提示" type="info" description="调整规则参数后，点击「保存所有配置」生效。下次排产将使用最新配置。" show-icon style="margin-bottom:15px" closable/>
    <el-row :gutter="16">
      <el-col :span="8" v-for="rule in rules" :key="rule.id" style="margin-bottom:16px">
        <el-card shadow="hover">
          <template #header>
            <div style="display:flex;justify-content:space-between;align-items:center">
              <span style="font-weight:bold;font-size:14px">{{ rule.rule_code }} {{ rule.rule_name }}</span>
              <el-switch v-model="rule.enabled" size="small"/>
            </div>
          </template>
          <div style="font-size:12px;color:#909399;margin-bottom:10px">{{ rule.rule_type }}</div>
          <div style="margin-bottom:8px">
            <span style="font-size:12px;color:#606266">优先级: {{ rule.priority }}</span>
            <el-slider v-model="rule.priority" :min="1" :max="100" size="small" show-input/>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>`,
  setup() {
    const rules = Vue.ref([]);
    const saving = Vue.ref(false);
    const fetch = async () => { try { rules.value = (await api.get('/rules')).data; } catch(e) { ElementPlus.ElMessage.error('加载规则失败'); } };
    Vue.onMounted(fetch);
    const saveAll = async () => {
      saving.value = true;
      try {
        for (const r of rules.value) {
          await api.put('/rules/' + r.id, { enabled: r.enabled, priority: r.priority, params: r.params });
        }
        ElementPlus.ElMessage.success('全部规则已保存');
      } catch(e) { ElementPlus.ElMessage.error('保存失败'); }
      finally { saving.value = false; }
    };
    return { rules, saving, saveAll };
  }
};
