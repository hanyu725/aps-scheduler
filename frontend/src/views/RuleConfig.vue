<template>
  <div>
    <div class="toolbar">
      <el-button type="primary" @click="handleSaveAll">保存所有配置</el-button>
    </div>
    <el-card v-for="rule in rules" :key="rule.id" class="rule-card">
      <div class="rule-row">
        <span class="rule-name">{{ rule.name }}</span>
        <div class="rule-controls">
          <span class="control-label">启用</span>
          <el-switch v-model="rule.enabled" />
          <span class="control-label">优先级</span>
          <el-slider v-model="rule.priority" :min="1" :max="100" show-input style="width:260px" />
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getRules, updateRule } from '../api'

const rules = ref([])

const fetchData = async () => {
  try {
    const res = await getRules()
    rules.value = (res.data || []).map(r => ({
      ...r,
      enabled: r.enabled === true || r.enabled === 1,
      priority: r.priority || 50
    }))
  } catch { ElMessage.error('获取规则配置失败') }
}

const handleSaveAll = async () => {
  try {
    for (const rule of rules.value) {
      await updateRule({ id: rule.id, enabled: rule.enabled, priority: rule.priority })
    }
    ElMessage.success('所有配置已保存')
  } catch { ElMessage.error('保存失败') }
}

onMounted(fetchData)
</script>

<style scoped>
.toolbar {
  margin-bottom: 16px;
}
.rule-card {
  margin-bottom: 12px;
}
.rule-row {
  display: flex;
  align-items: center;
  gap: 24px;
}
.rule-name {
  font-size: 15px;
  font-weight: 600;
  min-width: 150px;
}
.rule-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}
.control-label {
  font-size: 13px;
  color: #606266;
}
</style>
