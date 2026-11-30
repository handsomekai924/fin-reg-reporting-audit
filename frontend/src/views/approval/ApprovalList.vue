<template>
  <div class="page">
    <div class="toolbar">
      <el-select v-model="instanceId" placeholder="报表" class="instance" @change="loadVersions">
        <el-option
          v-for="item in instances"
          :key="item.id"
          :label="`${item.id} ${item.template_code} ${item.period_value}`"
          :value="item.id"
        />
      </el-select>
      <el-button type="primary" :disabled="!instanceId" @click="createVersion">
        创建版本
      </el-button>
      <el-button @click="loadVersions">刷新</el-button>
    </div>

    <el-table :data="versions" border>
      <el-table-column prop="version_no" label="版本" width="70" />
      <el-table-column prop="status" label="状态" width="130" />
      <el-table-column prop="created_by" label="创建人" min-width="120" />
      <el-table-column prop="checksum" label="校验和" min-width="220" />
      <el-table-column label="创建时间" min-width="170">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="260">
        <template #default="{ row }">
          <el-button
            v-if="['GENERATED', 'RETURNED', 'REJECTED'].includes(row.status)"
            link
            type="primary"
            @click="review(row)"
          >
            提交复核
          </el-button>
          <el-button
            v-if="row.status === 'PENDING_REVIEW' && canApprove"
            link
            type="primary"
            @click="approve(row)"
          >
            通过
          </el-button>
          <el-button
            v-if="row.status === 'PENDING_REVIEW' && canApprove"
            link
            type="danger"
            @click="reject(row)"
          >
            退回
          </el-button>
          <el-button
            v-if="row.status === 'APPROVED'"
            link
            type="primary"
            @click="submit(row)"
          >
            报送
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-table :data="receipts" border>
      <el-table-column prop="receipt_no" label="回执号" width="170" />
      <el-table-column prop="result" label="结果" width="100" />
      <el-table-column prop="code" label="代码" width="100" />
      <el-table-column prop="message" label="说明" min-width="240" />
      <el-table-column label="回执时间" min-width="170">
        <template #default="{ row }">{{ formatDateTime(row.received_at) }}</template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import * as api from '../../api/approval'
import { listReports } from '../../api/report'
import { useUserStore } from '../../stores/user'
import { formatDateTime } from '../../utils/datetime'

const instances = ref([])
const instanceId = ref(null)
const versions = ref([])
const receipts = ref([])
const user = useUserStore()
const canApprove = computed(() => ['reviewer', 'approver', 'admin'].includes(user.role))

async function loadInstances() {
  try {
    const response = await listReports()
    instances.value = response.data
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function loadVersions() {
  if (!instanceId.value) return
  try {
    const response = await api.listVersions(instanceId.value)
    versions.value = response.data
    const receiptResponse = await api.listReceipts()
    receipts.value = receiptResponse.data
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function createVersion() {
  try {
    await api.createVersion(instanceId.value)
    await loadVersions()
    ElMessage.success('已创建版本')
  } catch (error) {
    ElMessage.error(error.message)
  }
}

async function review(row) {
  try {
    const { value } = await ElMessageBox.prompt('复核说明', '提交复核', {
      inputValue: '',
      confirmButtonText: '提交'
    })
    await api.submitReview(row.id, value)
    await loadVersions()
    ElMessage.success('已提交复核')
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error.message || '操作失败')
  }
}

async function approve(row) {
  try {
    const { value } = await ElMessageBox.prompt('审批意见', '审批通过', {
      inputValue: '',
      confirmButtonText: '通过'
    })
    await api.approveVersion(row.id, value)
    await loadVersions()
    ElMessage.success('已通过')
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error.message || '操作失败')
  }
}

async function reject(row) {
  try {
    const { value } = await ElMessageBox.prompt('退回原因', '退回', {
      inputValue: '',
      confirmButtonText: '退回'
    })
    await api.rejectVersion(row.id, value)
    await loadVersions()
    ElMessage.success('已退回')
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error.message || '操作失败')
  }
}

async function submit(row) {
  try {
    await ElMessageBox.confirm(`报送版本 V${row.version_no}`, '报送确认', {
      type: 'warning'
    })
    const response = await api.submitVersion(row.id)
    await loadVersions()
    ElMessage.success(`回执：${response.data.receipt.result}`)
  } catch (error) {
    if (error !== 'cancel') ElMessage.error(error.message || '操作失败')
  }
}

onMounted(async () => {
  await loadInstances()
  const receiptResponse = await api.listReceipts()
  receipts.value = receiptResponse.data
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
  width: 300px;
}
</style>
