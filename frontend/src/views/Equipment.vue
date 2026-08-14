<template>
  <div>
    <el-card>
      <div class="toolbar">
        <el-button type="primary" @click="handleAdd">新增设备</el-button>
      </div>
      <el-table :data="tableData" border stripe>
        <el-table-column prop="code" label="编号" width="100" />
        <el-table-column prop="name" label="名称" width="150" />
        <el-table-column prop="type" label="类型" width="120" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === '运行中' ? 'success' : row.status === '维护中' ? 'warning' : 'info'">
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="capacity" label="产能" width="100" />
        <el-table-column prop="workshop" label="车间" width="120" />
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="handleEdit(row)">编辑</el-button>
            <el-popconfirm title="确定删除该设备吗？" @confirm="handleDelete(row)">
              <template #reference>
                <el-button size="small" type="danger">删除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑设备' : '新增设备'" width="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="编号">
          <el-input v-model="form.code" />
        </el-form-item>
        <el-form-item label="名称">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="类型">
          <el-input v-model="form.type" />
        </el-form-item>
        <el-form-item label="产能">
          <el-input v-model="form.capacity" />
        </el-form-item>
        <el-form-item label="车间">
          <el-input v-model="form.workshop" />
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="form.status" style="width:100%">
            <el-option label="运行中" value="运行中" />
            <el-option label="维护中" value="维护中" />
            <el-option label="停机" value="停机" />
          </el-select>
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
import { getEquipment, createEquipment, updateEquipment, deleteEquipment } from '../api'

const tableData = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const form = reactive({ code: '', name: '', type: '', capacity: '', workshop: '', status: '运行中' })
let editId = null

const fetchData = async () => {
  try {
    const res = await getEquipment()
    tableData.value = res.data || []
  } catch { ElMessage.error('获取设备列表失败') }
}

const handleAdd = () => {
  isEdit.value = false
  editId = null
  Object.assign(form, { code: '', name: '', type: '', capacity: '', workshop: '', status: '运行中' })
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
      await updateEquipment({ ...form, id: editId })
      ElMessage.success('更新成功')
    } else {
      await createEquipment(form)
      ElMessage.success('添加成功')
    }
    dialogVisible.value = false
    fetchData()
  } catch { ElMessage.error('操作失败') }
}

const handleDelete = async (row) => {
  try {
    await deleteEquipment(row.id)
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
