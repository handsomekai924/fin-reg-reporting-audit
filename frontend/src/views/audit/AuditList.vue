<template>
  <div class="page">
    <div class="toolbar">
      <el-select v-model="instanceId" placeholder="报表" class="instance" @change="loadDetail">
        <el-option
          v-for="item in instances"
          :key="item.id"
          :label="`${item.id} ${item.template_code} ${item.period_value}`"
          :value="item.id"
        />
      </el-select>
      <el-select v-model="itemCode" placeholder="数据项" class="item" :disabled="!instanceId">
        <el-option
          v-for="cell in cells"
          :key="cell.item_code"
          :label="`${cell.item_code} ${cell.item_name}`"
          :value="cell.item_code"
        />
      </el-select>
      <el-button :disabled="!instanceId || !itemCode" @click="loadProvenance">数据溯源</el-button>
      <el-button :disabled="!instanceId" @click="exportReport">下载报表</el-button>
    </div>

    <el-table :data="provenance.sources" border>
      <el-table-column prop="table" label="来源表" min-width="190" />
      <el-table-column prop="pk" label="记录主键" width="100" />
      <el-table-column prop="field" label="字段" min-width="110" />
      <el-table-column prop="value" label="原始值" width="140" align="right" />
    </el-table>

    <el-table v-if="canViewLogs" v-loading="loadingLogs" :data="logs" border>
      <el-table-column prop="id" label="编号" width="70" />
      <el-table-column label="时间" min-width="170">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column prop="actor" label="操作人" min-width="120" />
      <el-table-column prop="role" label="角色" min-width="100" />
      <el-table-column prop="action" label="业务动作" min-width="150" />
      <el-table-column label="对象" min-width="150">
        <template #default="{ row }">
          {{ OBJECT_LABELS[row.object_type] || row.object_type }}
          <span v-if="row.object_id">#{{ row.object_id }}</span>
        </template>
      </el-table-column>
      <el-table-column label="结果" width="90">
        <template #default="{ row }">
          <el-tag :type="row.result === 'SUCCESS' ? 'success' : 'danger'" size="small">
            {{ row.result === 'SUCCESS' ? '成功' : '失败' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="detail" label="详情" min-width="160" />
    </el-table>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'

import * as api from '../../api/audit'
import { getReport, listReports } from '../../api/report'
import { useUserStore } from '../../stores/user'
import { formatDateTime } from '../../utils/datetime'

const user = useUserStore()
const canViewLogs = computed(() => ['auditor', 'admin'].includes(user.role))

const OBJECT_LABELS = {
  report_template: '报送模板',
  template_item: '数据项',
  reporting_period: '报送期次',
  report_instance: '监管报表',
  validation_rule: '校验规则',
  rectification_task: '整改任务',
  report_version: '报送版本',
  report_submission: '报送记录'
}

const instances = ref([])
const instanceId = ref(null)
const cells = ref([])
const itemCode = ref('')
const provenance = ref({ sources: [] })
const logs = ref([])
const loadingLogs = ref(false)

async function loadInstances() {
  try {
    const response = await listReports()
    instances.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function loadDetail() {
  itemCode.value = ''
  provenance.value = { sources: [] }
  if (!instanceId.value) return
  try {
    const response = await getReport(instanceId.value)
    cells.value = response.data.cells
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function loadProvenance() {
  try {
    const response = await api.getProvenance(instanceId.value, itemCode.value)
    provenance.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function exportReport() {
  try {
    const blob = await api.downloadReport(instanceId.value)
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `report_${instanceId.value}.xlsx`
    link.click()
    URL.revokeObjectURL(url)
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function loadLogs() {
  if (!canViewLogs.value) return
  loadingLogs.value = true
  try {
    const response = await api.listLogs()
    logs.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  } finally {
    loadingLogs.value = false
  }
}

onMounted(async () => {
  await loadInstances()
  await loadLogs()
})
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

.instance {
  width: 280px;
}

.item {
  width: 240px;
}
</style>
