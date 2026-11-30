<template>
  <div class="forbidden">
    <div class="code">403</div>
    <div class="message">无权限访问</div>
  </div>
</template>

<style scoped>
.forbidden {
  height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  color: #303133;
}

.code {
  font-size: 56px;
  font-weight: 600;
  line-height: 1;
}

.message {
  font-size: 14px;
  color: #909399;
}
</style>
