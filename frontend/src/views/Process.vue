<template>
  <div>
    <el-card>
      <div class="toolbar">
        <el-button type="primary" @click="handleAdd">新增工序</el-button>
      </div>
      <el-table :data="tableData" border stripe>
        <el-table-column prop="code" label="编号" width="100" />
        <el-table-column prop="name" label="名称" width="150" />
        <el-table-column prop="seq" label="顺序号" width="80" />
        <el-table-column prop="equipment_type" label="所需设备类型" width="140" />
        <el-table-column prop="setup_time" label="准备时间(分钟)" width="120" />
        <el-table-column prop="process_time" label="加工时间(分钟)" width="120" />
        <el-table-column label="是否并行" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_parallel ? 'success' : 'info'">{{ row.is_parallel ? '是' : '否' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="handleEdit(row)">编辑</el-button>
            <el-popconfirm title="确定删除该工序吗？" @confirm="handleDelete(row)">
              <template #reference>
                <el-button size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑工序' : '新增工序'" width="500px">
      <el-form :model="form" label-width="130px">
        <el-form-item label="编号">
          <el-input v-model="form.code" />
        </el-form-item>
        <el-form-item label="名称">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="顺序号">
          <el-input-number v-model="form.seq" :min="1" />
        </el-form-item>
        <el-form-item label="所需设备类型">
          <el-input v-model="form.equipment_type" />
        </el-form-item>
        <el-form-item label="准备时间(分钟)">
          <el-input-number v-model="form.setup_time" :min="0" />
        </el-form-item>
        <el-form-item label="加工时间(分钟)">
          <el-input-number v-model="form.process_time" :min="0" />
        </el-form-item>
        <el-form-item label="是否并行">
          <el-switch v-model="form.is_parallel" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="handleSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getProcesses, createProcess, updateProcess, deleteProcess } from '../api'

const tableData = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const form = reactive({ code: '', name: '', seq: 1, equipment_type: '', setup_time: 0, process_time: 0, is_parallel: false })
let editId = null

const fetchData = async () => {
  try {
    const res = await getProcesses()
    tableData.value = res.data || []
  } catch { ElMessage.error('获取工序列表失败') }
}

const handleAdd = () => {
  isEdit.value = false
  editId = null
  Object.assign(form, { code: '', name: '', seq: 1, equipment_type: '', setup_time: 0, process_time: 0, is_parallel: false })
  dialogVisible.value = true
}

const handleEdit = (row) => {
  isEdit.value = true
  editId = row.id
  Object.assign(form, row)
  dialogVisible.value = true
}

const handleSave = async () => {
  try {
    if (isEdit.value) {
      await updateProcess({ ...form, id: editId })
      ElMessage.success('更新成功')
    } else {
      await createProcess(form)
      ElMessage.success('添加成功')
    }
    dialogVisible.value = false
    fetchData()
  } catch { ElMessage.error('操作失败') }
}

const handleDelete = async (row) => {
  try {
    await deleteProcess(row.id)
    ElMessage.success('删除成功')
    fetchData()
  } catch { ElMessage.error('删除失败') }
}

onMounted(fetchData)
</script>

<style scoped>
.toolbar {
  margin-bottom: 16px;
}
</style>
