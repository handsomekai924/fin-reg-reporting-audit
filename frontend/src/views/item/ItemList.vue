<template>
  <div class="page">
    <div class="toolbar">
      <el-input
        v-model="keyword"
        placeholder="编码或名称"
        clearable
        class="search"
        @keyup.enter="load"
      />
      <el-button @click="load">查询</el-button>
      <el-button type="primary" @click="openCreate">新建指标</el-button>
    </div>

    <el-table v-loading="loading" :data="items" border>
      <el-table-column prop="item_code" label="编码" width="160" />
      <el-table-column prop="name" label="名称" min-width="160" />
      <el-table-column prop="data_type" label="类型" min-width="100" />
      <el-table-column prop="unit" label="单位" min-width="80" />
      <el-table-column prop="version" label="版本" width="70" />
      <el-table-column prop="effective_from" label="生效日期" min-width="120" />
      <el-table-column prop="source_table" label="来源表" min-width="140" />
      <el-table-column label="操作" width="140">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑指标' : '新建指标'" width="640px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="编码" required>
          <el-input v-model="form.item_code" :disabled="!!form.id" maxlength="64" />
        </el-form-item>
        <el-form-item label="名称" required>
          <el-input v-model="form.name" maxlength="128" />
        </el-form-item>
        <el-form-item label="数据类型">
          <el-select v-model="form.data_type" class="full">
            <el-option v-for="item in DATA_TYPES" :key="item" :label="item" :value="item" />
          </el-select>
        </el-form-item>
        <el-form-item label="单位">
          <el-input v-model="form.unit" maxlength="16" />
        </el-form-item>
        <el-form-item label="生效日期">
          <el-date-picker
            v-model="form.effective_from"
            type="date"
            value-format="YYYY-MM-DD"
            class="full"
          />
        </el-form-item>
        <el-form-item label="口径">
          <el-input v-model="form.caliber" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="公式">
          <el-input v-model="form.formula" />
        </el-form-item>
        <el-form-item label="来源表">
          <el-input v-model="form.source_table" maxlength="64" />
        </el-form-item>
        <el-form-item label="来源字段">
          <el-input v-model="form.source_field" maxlength="64" />
        </el-form-item>
        <el-form-item label="过滤条件">
          <el-input v-model="form.source_filter" maxlength="255" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import * as api from '../../api/item'

const DATA_TYPES = ['DECIMAL', 'INTEGER', 'STRING', 'DATE', 'BOOLEAN']

const items = ref([])
const keyword = ref('')
const loading = ref(false)
const dialogVisible = ref(false)
const form = reactive({
  id: null,
  item_code: '',
  name: '',
  data_type: 'DECIMAL',
  unit: '',
  effective_from: null,
  caliber: '',
  formula: '',
  source_table: '',
  source_field: '',
  source_filter: ''
})

async function load() {
  loading.value = true
  try {
    const response = await api.listItems({ keyword: keyword.value || undefined })
    items.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loading.value = false
  }
}

function resetForm() {
  Object.assign(form, {
    id: null,
    item_code: '',
    name: '',
    data_type: 'DECIMAL',
    unit: '',
    effective_from: null,
    caliber: '',
    formula: '',
    source_table: '',
    source_field: '',
    source_filter: ''
  })
}

function openCreate() {
  resetForm()
  dialogVisible.value = true
}

function openEdit(row) {
  Object.assign(form, {
    id: row.id,
    item_code: row.item_code,
    name: row.name,
    data_type: row.data_type,
    unit: row.unit,
    effective_from: row.effective_from,
    caliber: row.caliber,
    formula: row.formula,
    source_table: row.source_table,
    source_field: row.source_field,
    source_filter: row.source_filter
  })
  dialogVisible.value = true
}

async function save() {
  if (!form.item_code.trim() || !form.name.trim()) {
    ElMessage.error('编码和名称不能为空')
    return
  }
  const payload = {
    item_code: form.item_code,
    name: form.name,
    data_type: form.data_type,
    unit: form.unit,
    effective_from: form.effective_from,
    caliber: form.caliber,
    formula: form.formula,
    source_table: form.source_table,
    source_field: form.source_field,
    source_filter: form.source_filter
  }
  try {
    if (form.id) {
      await api.updateItem(form.id, payload)
    } else {
      await api.createItem(payload)
    }
    dialogVisible.value = false
    await load()
    ElMessage.success('已保存')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function remove(row) {
  try {
    await ElMessageBox.confirm(`删除指标 ${row.item_code}`, '删除确认', {
      type: 'warning'
    })
    await api.deleteItem(row.id)
    await load()
    ElMessage.success('已删除')
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error.message || '操作失败')
  }
}

onMounted(load)
</script>

<style scoped>
.page {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
}

.search {
  width: 220px;
}

.full {
  width: 100%;
}
</style>
